from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.audit import add_audit
from app.auth import new_id
from app.care.plans import build_plan
from app.db import get_db
from app.deps import require_doctor
from app.flow import apply_status
from app.models import CarePlanRecord, ClinicalCase, CorrectionRecord, ReviewRecord, User, utcnow
from app.queries import case_audit, visible_case
from app.schemas import DecisionIn
from app.serialize import case_out, case_summary

router = APIRouter(prefix="/doctor", tags=["doctor"])

_QUEUE_ORDER = {
    "urgent": 0,
    "awaiting_review": 1,
    "function_recorded": 2,
    "screened": 3,
    "new": 4,
    "approved": 5,
    "referred": 6,
}


@router.get("/cases")
def list_cases(
    status: str | None = None,
    q: str | None = None,
    user: User = Depends(require_doctor),
    db: Session = Depends(get_db),
):
    stmt = select(ClinicalCase).options(
        joinedload(ClinicalCase.patient),
        joinedload(ClinicalCase.screening),
        joinedload(ClinicalCase.chair),
        joinedload(ClinicalCase.images),
        joinedload(ClinicalCase.review),
    )
    if status:
        stmt = stmt.where(ClinicalCase.status == status)
    if q:
        stmt = stmt.join(ClinicalCase.patient).where(User.name.ilike(f"%{q.strip()}%"))
    rows = list(db.scalars(stmt).unique())
    rows.sort(key=lambda item: (_QUEUE_ORDER.get(item.status, 9), -item.updated_at.timestamp()))
    return {"cases": [case_summary(item) for item in rows]}


@router.get("/cases/{case_id}")
def get_case(case_id: str, user: User = Depends(require_doctor), db: Session = Depends(get_db)):
    case = visible_case(db, case_id, user)
    add_audit(db, user.id, "case.viewed", case.id, {"by": "doctor"})
    db.commit()
    return case_out(case, user, case_audit(db, case.id))


@router.get("/cases/{case_id}/plan-preview")
def plan_preview(
    case_id: str,
    grade: int = 2,
    user: User = Depends(require_doctor),
    db: Session = Depends(get_db),
):
    if grade < 0 or grade > 4:
        raise HTTPException(status_code=422, detail="Grade must be from 0 to 4")
    case = visible_case(db, case_id, user)
    bmi = case.screening.bmi if case.screening is not None else None
    return build_plan(
        case.patient.language,
        grade=grade,
        bmi=bmi,
        patient_name=case.patient.name,
        doctor_name=user.name,
    )


@router.post("/cases/{case_id}/decision")
def decide(
    case_id: str,
    body: DecisionIn,
    user: User = Depends(require_doctor),
    db: Session = Depends(get_db),
):
    case = visible_case(db, case_id, user)
    if case.screening is None:
        raise HTTPException(status_code=400, detail="This case has no screening yet")
    if case.review is not None:
        raise HTTPException(status_code=409, detail="A decision is already recorded")

    latest = _latest_graded(case)
    ai_grade = latest.ai_grade if latest is not None else None
    corrected = ai_grade is not None and ai_grade != body.grade
    review = ReviewRecord(
        id=new_id(),
        case_id=case.id,
        doctor_id=user.id,
        grade=body.grade,
        ai_grade_at_review=ai_grade,
        corrected=corrected,
        notes=body.notes.strip(),
        decision=body.decision,
    )
    db.add(review)
    case.review = review

    if corrected and latest is not None:
        correction = CorrectionRecord(
            id=new_id(),
            case_id=case.id,
            image_id=latest.id,
            doctor_id=user.id,
            ai_grade=ai_grade,
            doctor_grade=body.grade,
            notes=body.notes.strip(),
        )
        db.add(correction)
        case.corrections.append(correction)
        add_audit(
            db,
            user.id,
            "grade.corrected",
            case.id,
            {"from": ai_grade, "to": body.grade, "image_id": latest.id},
        )

    kind = "exercise" if body.decision == "approve" else "referral"
    plan_body = build_plan(
        case.patient.language,
        grade=body.grade,
        bmi=case.screening.bmi,
        patient_name=case.patient.name,
        doctor_name=user.name,
        doctor_note=body.notes.strip(),
        kind=kind,
    )
    _apply_overrides(plan_body, body)
    plan = CarePlanRecord(
        id=new_id(),
        case_id=case.id,
        language=plan_body["language"],
        kind=plan_body["kind"],
        title=plan_body["title"],
        summary=plan_body["summary"],
        exercises=plan_body["exercises"],
        weight_guidance=plan_body["weight_guidance"],
        floor_sitting=plan_body["floor_sitting"],
        squatting=plan_body["squatting"],
        prayer=plan_body["prayer"],
        safety=plan_body["safety"],
        disclaimer=plan_body["disclaimer"],
        doctor_note=plan_body["doctor_note"],
        doctor_grade=body.grade,
        doctor_name=user.name,
        approved_by=user.id,
    )
    db.add(plan)
    case.care_plan = plan
    case.updated_at = utcnow()
    apply_status(case)
    action = "review.approved" if body.decision == "approve" else "review.referred"
    add_audit(db, user.id, action, case.id, {"grade": body.grade, "kind": kind})
    db.commit()
    loaded = visible_case(db, case.id, user)
    return case_out(loaded, user, case_audit(db, case.id))


def _latest_graded(case: ClinicalCase):
    graded = [image for image in case.images if image.ai_grade is not None]
    if graded:
        return graded[-1]
    return case.images[-1] if case.images else None


def _apply_overrides(plan: dict, body: DecisionIn) -> None:
    # A referral keeps its own wording. The exercise editor must not replace it.
    if plan["kind"] != "exercise":
        return
    if body.summary and body.summary.strip():
        plan["summary"] = body.summary.strip()
    if body.weight_guidance and body.weight_guidance.strip():
        plan["weight_guidance"] = body.weight_guidance.strip()
    if body.floor_sitting and body.floor_sitting.strip():
        plan["floor_sitting"] = body.floor_sitting.strip()
    if body.squatting and body.squatting.strip():
        plan["squatting"] = body.squatting.strip()
    if body.prayer and body.prayer.strip():
        plan["prayer"] = body.prayer.strip()
