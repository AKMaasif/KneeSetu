from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.audit import add_audit
from app.auth import new_id
from app.db import get_db
from app.deps import current_user, require_patient
from app.files import safe_path, write_bytes, write_png_b64
from app.flow import OPEN_STATUSES, apply_status
from app.ml_client import GradingError, get_grader
from app.models import ChairRecord, ClinicalCase, ImageRecord, ScreeningRecord, User, utcnow
from app.queries import case_audit, image_for_viewer, visible_case
from app.schemas import ChairIn, ScreeningIn
from app.screening.chair import score_chair_stand
from app.screening.score import ScreeningAnswers, score_screening
from app.serialize import case_out, plan_out

router = APIRouter(tags=["cases"])

MAX_BYTES = 15 * 1024 * 1024
ALLOWED_SUFFIXES = {".png", ".jpg", ".jpeg", ".dcm", ".dicom"}


@router.post("/cases")
def open_case(user: User = Depends(require_patient), db: Session = Depends(get_db)):
    existing = _open_case(db, user.id)
    if existing is not None:
        return case_out(visible_case(db, existing.id, user), user, [])
    case = ClinicalCase(id=new_id(), patient_id=user.id, status="new", updated_at=utcnow())
    db.add(case)
    add_audit(db, user.id, "case.created", case.id, {})
    db.commit()
    loaded = visible_case(db, case.id, user)
    return case_out(loaded, user, [])


@router.get("/cases/current")
def current_case(user: User = Depends(require_patient), db: Session = Depends(get_db)):
    case = _latest_case(db, user.id)
    if case is None:
        raise HTTPException(status_code=404, detail="No case yet")
    loaded = visible_case(db, case.id, user)
    add_audit(db, user.id, "case.viewed", loaded.id, {"by": "patient"})
    db.commit()
    return case_out(loaded, user, [])


@router.get("/cases/{case_id}")
def get_case(case_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    case = visible_case(db, case_id, user)
    add_audit(db, user.id, "case.viewed", case.id, {"by": user.role})
    db.commit()
    audit = case_audit(db, case.id) if user.role == "doctor" else []
    return case_out(case, user, audit)


@router.post("/cases/{case_id}/screening")
def submit_screening(
    case_id: str,
    body: ScreeningIn,
    user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    case = visible_case(db, case_id, user)
    if case.screening is not None:
        raise HTTPException(status_code=409, detail="Screening is already saved for this case")
    if case.review is not None:
        raise HTTPException(status_code=409, detail="This case is already closed")
    answers = ScreeningAnswers(**body.model_dump(exclude={"consent"}))
    result = score_screening(answers)
    record = ScreeningRecord(
        id=new_id(),
        case_id=case.id,
        age=answers.age,
        sex=answers.sex,
        height_cm=answers.height_cm,
        weight_kg=answers.weight_kg,
        bmi=result.bmi,
        answers=body.model_dump(exclude={"consent"}),
        points=result.points,
        factors=result.factors,
        acr_pattern=result.acr_pattern,
        acr_criteria_met=result.acr_criteria_met,
        red_flags=result.red_flags,
        risk_level=result.risk_level,
        recommendation=result.recommendation,
        notes=result.notes,
    )
    db.add(record)
    case.screening = record
    case.updated_at = utcnow()
    apply_status(case)
    add_audit(
        db,
        user.id,
        "screening.submitted",
        case.id,
        {"risk_level": result.risk_level, "recommendation": result.recommendation, "points": result.points},
    )
    db.commit()
    loaded = visible_case(db, case.id, user)
    return case_out(loaded, user, [])


@router.post("/cases/{case_id}/chair-stand")
def submit_chair(
    case_id: str,
    body: ChairIn,
    user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    case = visible_case(db, case_id, user)
    if case.screening is None:
        raise HTTPException(status_code=400, detail="Complete the questionnaire first")
    if case.chair is not None:
        raise HTTPException(status_code=409, detail="The chair-stand test is already saved")
    if case.review is not None:
        raise HTTPException(status_code=409, detail="This case is already closed")
    scored = score_chair_stand(body.repetitions, case.screening.age, case.screening.sex)
    record = ChairRecord(
        id=new_id(),
        case_id=case.id,
        repetitions=scored.repetitions,
        duration_seconds=scored.duration_seconds,
        age=scored.age,
        sex=scored.sex,
        band=scored.band,
        norm_low=scored.norm_low,
        norm_high=scored.norm_high,
        source=scored.source,
    )
    db.add(record)
    case.chair = record
    case.updated_at = utcnow()
    apply_status(case)
    add_audit(
        db,
        user.id,
        "chair_stand.submitted",
        case.id,
        {"repetitions": scored.repetitions, "band": scored.band, "source": scored.source},
    )
    db.commit()
    loaded = visible_case(db, case.id, user)
    return case_out(loaded, user, [])


@router.post("/cases/{case_id}/images")
async def upload_image(
    case_id: str,
    file: UploadFile = File(...),
    user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    case = visible_case(db, case_id, user)
    if case.screening is None:
        raise HTTPException(status_code=400, detail="Complete the questionnaire first")
    if case.review is not None:
        raise HTTPException(status_code=409, detail="This case is already closed")
    filename = Path(file.filename or "upload").name[:120] or "upload"
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Upload a JPG, PNG, or DICOM file")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File is larger than 15 MB")

    image_id = new_id()
    original_rel = f"{case.id}/orig-{image_id}{suffix}"
    write_bytes(original_rel, content)

    red_flags = bool(case.screening.red_flags)
    record = ImageRecord(
        id=image_id,
        case_id=case.id,
        original_filename=filename,
        original_path=original_rel,
        quality_ok=False,
        quality_issues=[],
        grading_status="skipped_red_flag" if red_flags else "pending",
        demo_mode=False,
        low_confidence=True,
        disclaimer=(
            "Red-flag symptoms were reported. Automatic grading was not run."
            if red_flags
            else None
        ),
    )
    if red_flags:
        _raster_preview(record, content)
    else:
        _apply_grade(record, filename, content, file.content_type or "application/octet-stream")
    db.add(record)
    case.images.append(record)
    case.updated_at = utcnow()
    apply_status(case)
    add_audit(
        db,
        user.id,
        "image.uploaded",
        case.id,
        {
            "image_id": image_id,
            "grading_status": record.grading_status,
            "quality_ok": record.quality_ok,
            "demo_mode": record.demo_mode,
        },
    )
    db.commit()
    loaded = visible_case(db, case.id, user)
    return case_out(loaded, user, [])


@router.get("/cases/{case_id}/care-plan")
def care_plan(case_id: str, user: User = Depends(require_patient), db: Session = Depends(get_db)):
    case = visible_case(db, case_id, user)
    if case.care_plan is None:
        raise HTTPException(status_code=404, detail="A doctor has not approved a plan yet")
    add_audit(db, user.id, "care_plan.viewed", case.id, {"kind": case.care_plan.kind})
    db.commit()
    return plan_out(case.care_plan)


@router.get("/images/{image_id}/preview")
def preview(image_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    image = image_for_viewer(db, image_id, user)
    if not image.preview_path:
        raise HTTPException(status_code=404, detail="No preview for this file")
    path = safe_path(image.preview_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="No preview for this file")
    return FileResponse(path, media_type="image/png")


@router.get("/images/{image_id}/heatmap")
def heatmap(image_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "doctor":
        raise HTTPException(status_code=404, detail="File not found")
    image = image_for_viewer(db, image_id, user)
    if not image.heatmap_path:
        raise HTTPException(status_code=404, detail="No heatmap for this file")
    path = safe_path(image.heatmap_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="No heatmap for this file")
    add_audit(db, user.id, "heatmap.viewed", image.case_id, {"image_id": image.id})
    db.commit()
    return FileResponse(path, media_type="image/png")


def _apply_grade(record: ImageRecord, filename: str, content: bytes, content_type: str) -> None:
    try:
        result = get_grader().grade_file(filename, content, content_type)
    except GradingError:
        record.grading_status = "service_unavailable"
        record.quality_ok = False
        record.quality_issues = ["service_unavailable"]
        record.disclaimer = "The grading service was not reachable. A doctor can still read the file."
        _raster_preview(record, content)
        return

    record.quality_ok = bool(result.get("quality_ok"))
    record.quality_issues = list(result.get("quality_issues") or [])
    record.demo_mode = bool(result.get("demo_mode"))
    record.model_version = result.get("model_version")
    record.disclaimer = result.get("disclaimer")
    record.low_confidence = bool(result.get("low_confidence", True))
    preview_rel = f"{record.case_id}/preview-{record.id}.png"
    heat_rel = f"{record.case_id}/heat-{record.id}.png"
    if write_png_b64(preview_rel, result.get("preview_png_base64")):
        record.preview_path = preview_rel
    else:
        _raster_preview(record, content)
    if result.get("kl_grade") is None:
        record.grading_status = "quality_failed" if not record.quality_ok else "ungraded"
        record.ai_grade = None
        return
    if write_png_b64(heat_rel, result.get("heatmap_png_base64")):
        record.heatmap_path = heat_rel
        record.heatmap_kind = result.get("heatmap_kind")
    record.ai_grade = int(result["kl_grade"])
    record.ai_confidence = result.get("confidence")
    record.ai_probabilities = result.get("probabilities")
    record.grading_status = "graded"


def _raster_preview(record: ImageRecord, content: bytes) -> None:
    suffix = Path(record.original_filename).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg"}:
        return
    try:
        from PIL import Image
        import io

        with Image.open(io.BytesIO(content)) as image:
            image = image.convert("RGB")
            image.thumbnail((640, 640))
            relative = f"{record.case_id}/preview-{record.id}.png"
            path = safe_path(relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            image.save(path, format="PNG")
            record.preview_path = relative
    except Exception:
        return


def _open_case(db: Session, patient_id: str) -> ClinicalCase | None:
    stmt = (
        select(ClinicalCase)
        .where(ClinicalCase.patient_id == patient_id, ClinicalCase.status.in_(OPEN_STATUSES))
        .options(joinedload(ClinicalCase.patient))
        .order_by(ClinicalCase.created_at.desc())
    )
    return db.scalars(stmt).first()


def _latest_case(db: Session, patient_id: str) -> ClinicalCase | None:
    stmt = (
        select(ClinicalCase)
        .where(ClinicalCase.patient_id == patient_id)
        .order_by(ClinicalCase.created_at.desc())
    )
    return db.scalars(stmt).first()
