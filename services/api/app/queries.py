from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import AuditEvent, ClinicalCase, ImageRecord, ReviewRecord, User


def load_case(db: Session, case_id: str) -> ClinicalCase | None:
    stmt = (
        select(ClinicalCase)
        .where(ClinicalCase.id == case_id)
        .options(
            joinedload(ClinicalCase.patient),
            joinedload(ClinicalCase.screening),
            joinedload(ClinicalCase.chair),
            joinedload(ClinicalCase.images),
            joinedload(ClinicalCase.review).joinedload(ReviewRecord.doctor),
            joinedload(ClinicalCase.care_plan),
            joinedload(ClinicalCase.corrections),
        )
    )
    return db.scalars(stmt).unique().one_or_none()


def visible_case(db: Session, case_id: str, user: User) -> ClinicalCase:
    case = load_case(db, case_id)
    if case is None or (user.role != "doctor" and case.patient_id != user.id):
        raise HTTPException(status_code=404, detail="Case not found")
    return case


def case_audit(db: Session, case_id: str) -> list[AuditEvent]:
    stmt = (
        select(AuditEvent)
        .where(AuditEvent.case_id == case_id)
        .options(joinedload(AuditEvent.actor))
        .order_by(AuditEvent.created_at.asc())
    )
    return list(db.scalars(stmt).unique())


def image_for_viewer(db: Session, image_id: str, user: User) -> ImageRecord:
    image = db.get(ImageRecord, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="File not found")
    case = db.get(ClinicalCase, image.case_id)
    if case is None or (user.role != "doctor" and case.patient_id != user.id):
        raise HTTPException(status_code=404, detail="File not found")
    return image
