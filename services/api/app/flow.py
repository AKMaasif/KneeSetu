"""Case status and the next step a patient should see.

A grade or a care plan exists only after a doctor records a decision.
Red-flag answers stay in the urgent lane until that decision, even if a
film was uploaded for the doctor to look at later.
"""

from __future__ import annotations

from app.models import ClinicalCase

OPEN_STATUSES = {"new", "screened", "function_recorded", "urgent", "awaiting_review"}


def refresh_status(case: ClinicalCase) -> str:
    if case.review is not None:
        return "approved" if case.review.decision == "approve" else "referred"
    if case.screening is not None and case.screening.recommendation == "urgent_referral":
        return "urgent"
    if case.images:
        return "awaiting_review"
    if case.chair is not None:
        return "function_recorded"
    if case.screening is not None:
        return "screened"
    return "new"


def apply_status(case: ClinicalCase) -> str:
    case.status = refresh_status(case)
    return case.status


def next_step(case: ClinicalCase) -> str:
    if case.status == "approved":
        return "plan"
    if case.status == "referred":
        return "referred"
    if case.screening is None:
        return "screening"
    if case.status == "urgent":
        return "waiting" if case.images else "urgent"
    if case.chair is None:
        return "chair"
    if not case.images:
        return "upload"
    return "waiting"
