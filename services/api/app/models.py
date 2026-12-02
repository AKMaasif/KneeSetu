from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))
    language: Mapped[str] = mapped_column(String(8), default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    cases: Mapped[list[ClinicalCase]] = relationship(back_populates="patient")


class ClinicalCase(Base):
    __tablename__ = "cases"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    patient: Mapped[User] = relationship(back_populates="cases")
    screening: Mapped[ScreeningRecord | None] = relationship(
        back_populates="case", cascade="all, delete-orphan", uselist=False
    )
    chair: Mapped[ChairRecord | None] = relationship(
        back_populates="case", cascade="all, delete-orphan", uselist=False
    )
    images: Mapped[list[ImageRecord]] = relationship(
        back_populates="case", cascade="all, delete-orphan", order_by="ImageRecord.created_at"
    )
    review: Mapped[ReviewRecord | None] = relationship(
        back_populates="case", cascade="all, delete-orphan", uselist=False
    )
    care_plan: Mapped[CarePlanRecord | None] = relationship(
        back_populates="case", cascade="all, delete-orphan", uselist=False
    )
    corrections: Mapped[list[CorrectionRecord]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )


class ScreeningRecord(Base):
    __tablename__ = "screenings"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), unique=True)
    age: Mapped[int] = mapped_column(Integer)
    sex: Mapped[str] = mapped_column(String(16))
    height_cm: Mapped[float] = mapped_column(Float)
    weight_kg: Mapped[float] = mapped_column(Float)
    bmi: Mapped[float] = mapped_column(Float)
    answers: Mapped[dict] = mapped_column(JSON)
    points: Mapped[int] = mapped_column(Integer)
    factors: Mapped[list] = mapped_column(JSON)
    acr_pattern: Mapped[bool] = mapped_column(Boolean, default=False)
    acr_criteria_met: Mapped[int] = mapped_column(Integer, default=0)
    red_flags: Mapped[list] = mapped_column(JSON)
    risk_level: Mapped[str] = mapped_column(String(20))
    recommendation: Mapped[str] = mapped_column(String(40))
    notes: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped[ClinicalCase] = relationship(back_populates="screening")


class ChairRecord(Base):
    __tablename__ = "chair_stands"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), unique=True)
    repetitions: Mapped[int] = mapped_column(Integer)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=30)
    age: Mapped[int] = mapped_column(Integer)
    sex: Mapped[str] = mapped_column(String(16))
    band: Mapped[str] = mapped_column(String(32))
    norm_low: Mapped[int | None] = mapped_column(Integer, nullable=True)
    norm_high: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped[ClinicalCase] = relationship(back_populates="chair")


class ImageRecord(Base):
    __tablename__ = "images"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), index=True)
    original_filename: Mapped[str] = mapped_column(String(200))
    original_path: Mapped[str] = mapped_column(String(300))
    preview_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    heatmap_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    quality_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    quality_issues: Mapped[list] = mapped_column(JSON)
    grading_status: Mapped[str] = mapped_column(String(40))
    ai_grade: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_probabilities: Mapped[list | None] = mapped_column(JSON, nullable=True)
    demo_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    low_confidence: Mapped[bool] = mapped_column(Boolean, default=True)
    model_version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    heatmap_kind: Mapped[str | None] = mapped_column(String(40), nullable=True)
    disclaimer: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped[ClinicalCase] = relationship(back_populates="images")


class ReviewRecord(Base):
    __tablename__ = "reviews"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), unique=True)
    doctor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    grade: Mapped[int] = mapped_column(Integer)
    ai_grade_at_review: Mapped[int | None] = mapped_column(Integer, nullable=True)
    corrected: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")
    decision: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped[ClinicalCase] = relationship(back_populates="review")
    doctor: Mapped[User] = relationship()


class CorrectionRecord(Base):
    __tablename__ = "grade_corrections"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), index=True)
    image_id: Mapped[str | None] = mapped_column(ForeignKey("images.id"), nullable=True)
    doctor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    ai_grade: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doctor_grade: Mapped[int] = mapped_column(Integer)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped[ClinicalCase] = relationship(back_populates="corrections")


class CarePlanRecord(Base):
    __tablename__ = "care_plans"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id"), unique=True)
    language: Mapped[str] = mapped_column(String(8))
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[str] = mapped_column(Text)
    exercises: Mapped[list] = mapped_column(JSON)
    weight_guidance: Mapped[str] = mapped_column(Text, default="")
    floor_sitting: Mapped[str] = mapped_column(Text, default="")
    squatting: Mapped[str] = mapped_column(Text, default="")
    prayer: Mapped[str] = mapped_column(Text, default="")
    safety: Mapped[str] = mapped_column(Text, default="")
    disclaimer: Mapped[str] = mapped_column(Text, default="")
    doctor_note: Mapped[str] = mapped_column(Text, default="")
    doctor_grade: Mapped[int] = mapped_column(Integer)
    doctor_name: Mapped[str] = mapped_column(String(120))
    approved_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped[ClinicalCase] = relationship(back_populates="care_plan")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(60))
    case_id: Mapped[str | None] = mapped_column(ForeignKey("cases.id"), index=True, nullable=True)
    detail: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    actor: Mapped[User | None] = relationship()
