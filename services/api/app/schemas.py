from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


def clean_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) < 5 or len(email) > 200 or email.count("@") != 1:
        raise ValueError("Enter a valid email")
    local, domain = email.split("@")
    if not local or not domain or "." not in domain:
        raise ValueError("Enter a valid email")
    return email


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str
    password: str = Field(min_length=8, max_length=200)
    language: Literal["en", "hi", "ar"] = "en"

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return clean_email(value)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Enter a name")
        return cleaned


class LoginIn(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return clean_email(value)


class LanguageIn(BaseModel):
    language: Literal["en", "hi", "ar"]


class ScreeningIn(BaseModel):
    consent: Literal[True]
    age: int = Field(ge=18, le=110)
    sex: Literal["female", "male", "other"]
    height_cm: float = Field(ge=100, le=230)
    weight_kg: float = Field(ge=30, le=250)
    pain_week: int = Field(ge=0, le=4)
    pain_walk: int = Field(ge=0, le=4)
    pain_stairs: int = Field(ge=0, le=4)
    pain_rising: int = Field(ge=0, le=4)
    stiffness_minutes: int = Field(ge=0, le=240)
    stiffness_after_rest: int = Field(ge=0, le=4)
    crepitus: bool
    swelling: int = Field(ge=0, le=3)
    bony_tenderness: bool
    difficulty_squat: int = Field(ge=0, le=4)
    difficulty_kneel: int = Field(ge=0, le=4)
    difficulty_walk: int = Field(ge=0, le=4)
    giving_way: bool
    red_fever: bool
    red_sudden_swelling: bool
    red_injury: bool
    red_night_pain: bool
    red_cannot_bear_weight: bool


class ChairIn(BaseModel):
    repetitions: int = Field(ge=0, le=40)


class DecisionIn(BaseModel):
    grade: int = Field(ge=0, le=4)
    notes: str = Field(default="", max_length=4000)
    decision: Literal["approve", "refer"]
    summary: str | None = Field(default=None, max_length=4000)
    weight_guidance: str | None = Field(default=None, max_length=4000)
    floor_sitting: str | None = Field(default=None, max_length=4000)
    squatting: str | None = Field(default=None, max_length=4000)
    prayer: str | None = Field(default=None, max_length=4000)
