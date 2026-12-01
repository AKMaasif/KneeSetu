"""Explainable points model for a knee-pain screening questionnaire.

The questions cover the same ground as everyday knee clinics: pain,
stiffness, grinding, swelling, and what the person can still do at home.
A short pattern modelled on the American College of Rheumatology clinical
picture (knee pain plus several of age, brief morning stiffness, crepitus,
and joint-line tenderness) can raise the level. This is not a licensed
copy of KOOS, WOMAC, or any other published form, and it has not been
validated as a diagnostic test. Red-flag symptoms skip the usual path and
ask for an urgent clinical review.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ScreeningAnswers:
    age: int
    sex: str
    height_cm: float
    weight_kg: float
    pain_week: int
    pain_walk: int
    pain_stairs: int
    pain_rising: int
    stiffness_minutes: int
    stiffness_after_rest: int
    crepitus: bool
    swelling: int
    bony_tenderness: bool
    difficulty_squat: int
    difficulty_kneel: int
    difficulty_walk: int
    giving_way: bool
    red_fever: bool
    red_sudden_swelling: bool
    red_injury: bool
    red_night_pain: bool
    red_cannot_bear_weight: bool


@dataclass
class ScreeningResult:
    bmi: float
    points: int
    factors: list[dict]
    acr_pattern: bool
    acr_criteria_met: int
    red_flags: list[str]
    risk_level: str
    recommendation: str
    notes: list[str] = field(default_factory=list)


def body_mass_index(height_cm: float, weight_kg: float) -> float:
    metres = height_cm / 100.0
    return weight_kg / (metres * metres)


def score_screening(answers: ScreeningAnswers) -> ScreeningResult:
    bmi = body_mass_index(answers.height_cm, answers.weight_kg)
    points = 0
    factors: list[dict] = []

    def add(code: str, amount: int) -> None:
        nonlocal points
        if amount <= 0:
            return
        points += amount
        factors.append({"code": code, "points": amount})

    if answers.age >= 50:
        add("age_50_plus", 2)
    if answers.age >= 65:
        add("age_65_plus", 1)
    if answers.sex == "female":
        add("female_sex", 1)

    if bmi >= 30:
        add("bmi_30_plus", 2)
    elif bmi >= 25:
        add("bmi_25_plus", 1)

    pain_sum = (
        answers.pain_week
        + answers.pain_walk
        + answers.pain_stairs
        + answers.pain_rising
    )
    add("pain", pain_sum // 2)

    if 1 <= answers.stiffness_minutes <= 30:
        add("brief_morning_stiffness", 2)
    elif answers.stiffness_minutes > 30:
        add("prolonged_morning_stiffness", 1)

    if answers.stiffness_after_rest >= 2:
        add("stiffness_after_rest", 1)
    if answers.crepitus:
        add("crepitus", 2)
    if answers.bony_tenderness:
        add("bony_tenderness", 1)
    if answers.swelling >= 2:
        add("swelling", 1)
    if answers.giving_way:
        add("giving_way", 1)
    if answers.red_night_pain:
        add("night_pain", 1)

    function_sum = (
        answers.difficulty_squat + answers.difficulty_kneel + answers.difficulty_walk
    )
    add("function_limits", function_sum // 3)

    criteria = 0
    if answers.age > 50:
        criteria += 1
    if 1 <= answers.stiffness_minutes <= 30:
        criteria += 1
    if answers.crepitus:
        criteria += 1
    if answers.bony_tenderness:
        criteria += 1
    acr_pattern = answers.pain_week >= 1 and criteria >= 3

    red_flags: list[str] = []
    if answers.red_fever:
        red_flags.append("fever")
    if answers.red_sudden_swelling:
        red_flags.append("sudden_hot_swelling")
    if answers.red_injury:
        red_flags.append("recent_injury")
    if answers.red_cannot_bear_weight:
        red_flags.append("cannot_bear_weight")

    notes: list[str] = []
    if red_flags:
        level = "urgent"
        recommendation = "urgent_referral"
        notes.append("red_flags_skip_ai")
    elif points >= 12 or (acr_pattern and points >= 9):
        level = "high"
        recommendation = "xray_recommended"
    elif points >= 6 or acr_pattern:
        level = "moderate"
        recommendation = "xray_recommended"
    else:
        level = "low"
        recommendation = "self_care_recheck"

    if acr_pattern and not red_flags:
        notes.append("clinical_pattern")
    if answers.stiffness_minutes > 30 and not red_flags:
        notes.append("prolonged_stiffness_review")

    return ScreeningResult(
        bmi=round(bmi, 1),
        points=points,
        factors=factors,
        acr_pattern=acr_pattern,
        acr_criteria_met=criteria,
        red_flags=red_flags,
        risk_level=level,
        recommendation=recommendation,
        notes=notes,
    )
