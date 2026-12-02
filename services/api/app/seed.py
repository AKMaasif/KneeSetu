"""Fictional demo clinic.

The people, films, and grades in this module are invented so the app can be
clicked through with no hospital data. The X-ray pictures are drawings, not
radiographs. Grades are labelled demo mode.
"""

from __future__ import annotations

import io
from datetime import timedelta

from PIL import Image, ImageDraw
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_password, new_id
from app.care.plans import build_plan
from app.files import write_bytes
from app.models import (
    CarePlanRecord,
    ChairRecord,
    ClinicalCase,
    CorrectionRecord,
    ImageRecord,
    ReviewRecord,
    ScreeningRecord,
    User,
    utcnow,
)
from app.screening.chair import score_chair_stand
from app.screening.score import ScreeningAnswers, score_screening

DEMO_PASSWORD = "demo-kneesetu"


def seed(db: Session) -> None:
    existing = db.scalar(select(User).where(User.email == "doctor@kneesetu.demo"))
    if existing is not None:
        return

    doctor = _user("doctor@kneesetu.demo", "Dr. Meera Fernando", "doctor", "en")
    priya = _user("priya@kneesetu.demo", "Priya Nair", "patient", "en")
    asha = _user("asha@kneesetu.demo", "आशा शर्मा", "patient", "hi")
    layla = _user("layla@kneesetu.demo", "ليلى حسن", "patient", "ar")
    db.add_all([doctor, priya, asha, layla])

    _pending(
        db,
        patient=priya,
        answers=_answers(age=58, sex="female", height_cm=160, weight_kg=74, pain=2, stiff=10),
        stands=10,
        grade=2,
        caption="PRIYA",
        gap=18,
    )
    _pending(
        db,
        patient=asha,
        answers=_answers(age=67, sex="female", height_cm=155, weight_kg=78, pain=3, stiff=12, squat=3),
        stands=9,
        grade=3,
        caption="ASHA",
        gap=12,
    )
    _approved_layla(db, doctor, layla)
    db.commit()


def _user(email: str, name: str, role: str, language: str) -> User:
    return User(
        id=new_id(),
        email=email,
        name=name,
        password_hash=hash_password(DEMO_PASSWORD),
        role=role,
        language=language,
    )


def _answers(**kwargs) -> ScreeningAnswers:
    pain = kwargs.pop("pain")
    squat = kwargs.pop("squat", 2)
    return ScreeningAnswers(
        pain_week=pain,
        pain_walk=pain,
        pain_stairs=min(4, pain + 1),
        pain_rising=pain,
        stiffness_minutes=kwargs.pop("stiff"),
        stiffness_after_rest=2,
        crepitus=True,
        swelling=1,
        bony_tenderness=True,
        difficulty_squat=squat,
        difficulty_kneel=squat,
        difficulty_walk=2,
        giving_way=False,
        red_fever=False,
        red_sudden_swelling=False,
        red_injury=False,
        red_night_pain=False,
        red_cannot_bear_weight=False,
        **kwargs,
    )


def _pending(db: Session, patient: User, answers: ScreeningAnswers, stands: int, grade: int, caption: str, gap: int) -> None:
    from app.audit import add_audit
    from app.flow import apply_status

    now = utcnow()
    case = ClinicalCase(id=new_id(), patient_id=patient.id, status="new", created_at=now, updated_at=now)
    screening = _screening(case.id, answers, now)
    chair = _chair(case.id, stands, screening, now + timedelta(minutes=2))
    image = _image(case.id, grade, caption, gap, now + timedelta(minutes=4))
    case.screening = screening
    case.chair = chair
    case.images = [image]
    apply_status(case)
    case.updated_at = now + timedelta(minutes=4)
    db.add(case)
    add_audit(db, patient.id, "case.created", case.id, {})
    add_audit(db, patient.id, "screening.submitted", case.id, {"risk_level": screening.risk_level})
    add_audit(db, patient.id, "chair_stand.submitted", case.id, {"repetitions": stands, "band": chair.band})
    add_audit(db, patient.id, "image.uploaded", case.id, {"image_id": image.id, "demo_mode": True})


def _approved_layla(db: Session, doctor: User, patient: User) -> None:
    from app.audit import add_audit
    from app.flow import apply_status

    now = utcnow() - timedelta(days=1)
    case = ClinicalCase(id=new_id(), patient_id=patient.id, status="new", created_at=now, updated_at=now)
    answers = _answers(age=54, sex="female", height_cm=162, weight_kg=82, pain=2, stiff=15, squat=3)
    screening = _screening(case.id, answers, now)
    chair = _chair(case.id, 14, screening, now + timedelta(minutes=3))
    image = _image(case.id, 3, "LAYLA", 16, now + timedelta(minutes=6))
    review = ReviewRecord(
        id=new_id(),
        case_id=case.id,
        doctor_id=doctor.id,
        grade=2,
        ai_grade_at_review=3,
        corrected=True,
        notes="Symptoms fit a milder grade than the demo number. Home plan, and review if kneeling for prayer stays painful.",
        decision="approve",
        created_at=now + timedelta(hours=2),
    )
    correction = CorrectionRecord(
        id=new_id(),
        case_id=case.id,
        image_id=image.id,
        doctor_id=doctor.id,
        ai_grade=3,
        doctor_grade=2,
        notes=review.notes,
        created_at=review.created_at,
    )
    plan_body = build_plan(
        "ar",
        grade=2,
        bmi=screening.bmi,
        patient_name=patient.name,
        doctor_name=doctor.name,
        doctor_note=review.notes,
    )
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
        doctor_grade=2,
        doctor_name=doctor.name,
        approved_by=doctor.id,
        approved_at=review.created_at,
    )
    case.screening = screening
    case.chair = chair
    case.images = [image]
    case.review = review
    case.care_plan = plan
    apply_status(case)
    case.updated_at = review.created_at
    db.add(case)
    # The image row has to exist before the correction, because that foreign key is nullable
    # and Postgres will not reorder the insert on its own.
    db.flush()
    case.corrections.append(correction)
    db.add(correction)
    add_audit(db, patient.id, "screening.submitted", case.id, {"risk_level": screening.risk_level})
    add_audit(db, patient.id, "image.uploaded", case.id, {"image_id": image.id, "demo_mode": True})
    add_audit(db, doctor.id, "grade.corrected", case.id, {"from": 3, "to": 2, "image_id": image.id})
    add_audit(db, doctor.id, "review.approved", case.id, {"grade": 2})
    add_audit(db, patient.id, "care_plan.viewed", case.id, {"kind": "exercise"})


def _screening(case_id: str, answers: ScreeningAnswers, when) -> ScreeningRecord:
    result = score_screening(answers)
    raw = {
        "age": answers.age,
        "sex": answers.sex,
        "height_cm": answers.height_cm,
        "weight_kg": answers.weight_kg,
        "pain_week": answers.pain_week,
        "pain_walk": answers.pain_walk,
        "pain_stairs": answers.pain_stairs,
        "pain_rising": answers.pain_rising,
        "stiffness_minutes": answers.stiffness_minutes,
        "stiffness_after_rest": answers.stiffness_after_rest,
        "crepitus": answers.crepitus,
        "swelling": answers.swelling,
        "bony_tenderness": answers.bony_tenderness,
        "difficulty_squat": answers.difficulty_squat,
        "difficulty_kneel": answers.difficulty_kneel,
        "difficulty_walk": answers.difficulty_walk,
        "giving_way": answers.giving_way,
        "red_fever": answers.red_fever,
        "red_sudden_swelling": answers.red_sudden_swelling,
        "red_injury": answers.red_injury,
        "red_night_pain": answers.red_night_pain,
        "red_cannot_bear_weight": answers.red_cannot_bear_weight,
    }
    return ScreeningRecord(
        id=new_id(),
        case_id=case_id,
        age=answers.age,
        sex=answers.sex,
        height_cm=answers.height_cm,
        weight_kg=answers.weight_kg,
        bmi=result.bmi,
        answers=raw,
        points=result.points,
        factors=result.factors,
        acr_pattern=result.acr_pattern,
        acr_criteria_met=result.acr_criteria_met,
        red_flags=result.red_flags,
        risk_level=result.risk_level,
        recommendation=result.recommendation,
        notes=result.notes,
        created_at=when,
    )


def _chair(case_id: str, stands: int, screening: ScreeningRecord, when) -> ChairRecord:
    scored = score_chair_stand(stands, screening.age, screening.sex)
    return ChairRecord(
        id=new_id(),
        case_id=case_id,
        repetitions=scored.repetitions,
        duration_seconds=30,
        age=scored.age,
        sex=scored.sex,
        band=scored.band,
        norm_low=scored.norm_low,
        norm_high=scored.norm_high,
        source=scored.source,
        created_at=when,
    )


def _image(case_id: str, grade: int, caption: str, gap: int, when) -> ImageRecord:
    image_id = new_id()
    preview = _draw_film(caption, gap)
    heat = _draw_heat(gap)
    original_rel = f"{case_id}/orig-{image_id}.png"
    preview_rel = f"{case_id}/preview-{image_id}.png"
    heat_rel = f"{case_id}/heat-{image_id}.png"
    write_bytes(original_rel, preview)
    write_bytes(preview_rel, preview)
    write_bytes(heat_rel, heat)
    probs = [0.08, 0.12, 0.2, 0.18, 0.42]
    probs[grade] = 0.46
    scale = sum(probs)
    probs = [round(item / scale, 2) for item in probs]
    return ImageRecord(
        id=image_id,
        case_id=case_id,
        original_filename=f"{caption.lower()}-synthetic.png",
        original_path=original_rel,
        preview_path=preview_rel,
        heatmap_path=heat_rel,
        quality_ok=True,
        quality_issues=[],
        grading_status="graded",
        ai_grade=grade,
        ai_confidence=0.42,
        ai_probabilities=probs,
        demo_mode=True,
        low_confidence=True,
        model_version="demo-mock-0.1",
        heatmap_kind="demo_saliency",
        disclaimer="Demo mode. No trained weights were loaded. This grade is not clinical.",
        created_at=when,
    )


def _draw_film(caption: str, gap: int) -> bytes:
    image = Image.new("RGB", (360, 440), (14, 18, 20))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([124, 28, 228, 196], radius=40, fill=(224, 224, 216))
    draw.rounded_rectangle([132, 196 + gap, 236, 412], radius=28, fill=(196, 196, 188))
    draw.ellipse([206, 150, 286, 236], fill=(160, 162, 158))
    draw.text((16, 14), "SYNTHETIC DEMO", fill=(236, 226, 206))
    draw.text((16, 34), "NOT A RADIOGRAPH", fill=(210, 196, 170))
    draw.text((16, 54), caption, fill=(236, 226, 206))
    return _png(image)


def _draw_heat(gap: int) -> bytes:
    image = Image.new("RGBA", (360, 440), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    centre = 196 + gap // 2
    draw.ellipse([110, centre - 28, 250, centre + 36], fill=(184, 90, 61, 150))
    draw.ellipse([150, centre - 10, 210, centre + 16], fill=(240, 180, 90, 180))
    return _png(image)


def _png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
