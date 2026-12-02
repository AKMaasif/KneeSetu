from __future__ import annotations

from app.flow import next_step
from app.models import AuditEvent, CarePlanRecord, ClinicalCase, ImageRecord, User


def iso(value) -> str:
    return value.isoformat()


def user_out(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "language": user.language,
    }


def image_out(image: ImageRecord, reveal_ai: bool) -> dict:
    body = {
        "id": image.id,
        "filename": image.original_filename,
        "created_at": iso(image.created_at),
        "quality_ok": image.quality_ok,
        "quality_issues": image.quality_issues or [],
        "grading_status": image.grading_status,
        "preview_url": f"/images/{image.id}/preview",
    }
    if not reveal_ai:
        return body
    body.update(
        {
            "ai_grade": image.ai_grade,
            "ai_confidence": image.ai_confidence,
            "ai_probabilities": image.ai_probabilities,
            "demo_mode": image.demo_mode,
            "low_confidence": image.low_confidence,
            "model_version": image.model_version,
            "heatmap_kind": image.heatmap_kind,
            "heatmap_url": f"/images/{image.id}/heatmap" if image.heatmap_path else None,
            "disclaimer": image.disclaimer,
        }
    )
    return body


def plan_out(plan: CarePlanRecord) -> dict:
    return {
        "language": plan.language,
        "kind": plan.kind,
        "title": plan.title,
        "summary": plan.summary,
        "exercises": plan.exercises or [],
        "weight_guidance": plan.weight_guidance,
        "floor_sitting": plan.floor_sitting,
        "squatting": plan.squatting,
        "prayer": plan.prayer,
        "safety": plan.safety,
        "disclaimer": plan.disclaimer,
        "doctor_note": plan.doctor_note,
        "doctor_grade": plan.doctor_grade,
        "doctor_name": plan.doctor_name,
        "approved_at": iso(plan.approved_at),
    }


def case_out(case: ClinicalCase, viewer: User, audit: list[AuditEvent] | None = None) -> dict:
    reveal_ai = viewer.role == "doctor"
    screening = None
    if case.screening is not None:
        item = case.screening
        screening = {
            "age": item.age,
            "sex": item.sex,
            "height_cm": item.height_cm,
            "weight_kg": item.weight_kg,
            "bmi": item.bmi,
            "answers": item.answers,
            "points": item.points,
            "factors": item.factors,
            "acr_pattern": item.acr_pattern,
            "acr_criteria_met": item.acr_criteria_met,
            "red_flags": item.red_flags,
            "risk_level": item.risk_level,
            "recommendation": item.recommendation,
            "notes": item.notes,
            "created_at": iso(item.created_at),
        }
    chair = None
    if case.chair is not None:
        item = case.chair
        chair = {
            "repetitions": item.repetitions,
            "duration_seconds": item.duration_seconds,
            "age": item.age,
            "sex": item.sex,
            "band": item.band,
            "norm_low": item.norm_low,
            "norm_high": item.norm_high,
            "source": item.source,
            "created_at": iso(item.created_at),
        }
    review = None
    if case.review is not None:
        item = case.review
        review = {
            "grade": item.grade,
            "notes": item.notes,
            "decision": item.decision,
            "corrected": item.corrected,
            "ai_grade_at_review": item.ai_grade_at_review if reveal_ai else None,
            "doctor_name": item.doctor.name if item.doctor is not None else "",
            "created_at": iso(item.created_at),
        }
    corrections = []
    if reveal_ai:
        corrections = [
            {
                "id": item.id,
                "image_id": item.image_id,
                "ai_grade": item.ai_grade,
                "doctor_grade": item.doctor_grade,
                "notes": item.notes,
                "created_at": iso(item.created_at),
            }
            for item in case.corrections
        ]
    events = []
    if reveal_ai and audit is not None:
        events = [
            {
                "id": item.id,
                "action": item.action,
                "actor_id": item.actor_id,
                "actor_name": item.actor.name if item.actor is not None else "",
                "detail": item.detail,
                "created_at": iso(item.created_at),
            }
            for item in audit
        ]
    return {
        "id": case.id,
        "status": case.status,
        "next_step": next_step(case),
        "created_at": iso(case.created_at),
        "updated_at": iso(case.updated_at),
        "patient": user_out(case.patient),
        "screening": screening,
        "chair_stand": chair,
        "images": [image_out(image, reveal_ai) for image in case.images],
        "review": review,
        "care_plan": plan_out(case.care_plan) if case.care_plan is not None else None,
        "corrections": corrections,
        "audit": events,
    }


def case_summary(case: ClinicalCase) -> dict:
    latest = case.images[-1] if case.images else None
    return {
        "id": case.id,
        "status": case.status,
        "next_step": next_step(case),
        "updated_at": iso(case.updated_at),
        "patient": {
            "id": case.patient.id,
            "name": case.patient.name,
            "language": case.patient.language,
        },
        "risk_level": case.screening.risk_level if case.screening else None,
        "recommendation": case.screening.recommendation if case.screening else None,
        "red_flags": case.screening.red_flags if case.screening else [],
        "chair_band": case.chair.band if case.chair else None,
        "ai_grade": latest.ai_grade if latest else None,
        "demo_mode": latest.demo_mode if latest else None,
        "doctor_grade": case.review.grade if case.review else None,
    }
