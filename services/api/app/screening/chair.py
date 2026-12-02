"""30-second chair-stand scoring.

Ages 60 and over use the normal ranges published by Rikli and Jones for the
Senior Fitness Test (Rikli RE, Jones CJ. Functional fitness normative scores
for community-residing older adults, ages 60-94. J Aging Phys Act. 1999).
A count inside the published range is "average". Below the lower end is
"below average". Above the upper end is "above average".

Ages 18 to 59 do not have those published bands. The table below is a
demonstration estimate so the screen can still give a plain-language result.
It is marked source="demo_estimate_under_60" and must be replaced with a
locally checked reference table before any clinical use.

The published table is split into women and men. Any other answer is not
forced into one of those rows; the count is stored and a clinician is asked
to interpret it.
"""

from __future__ import annotations

from dataclasses import dataclass

# (age_min, age_max, women_low, women_high, men_low, men_high)
_RIKLI_JONES = (
    (60, 64, 12, 17, 14, 19),
    (65, 69, 11, 16, 12, 18),
    (70, 74, 10, 15, 12, 17),
    (75, 79, 10, 15, 11, 17),
    (80, 84, 9, 14, 10, 15),
    (85, 89, 8, 13, 8, 14),
    (90, 120, 4, 11, 7, 12),
)

# Demonstration only. Not from Rikli and Jones.
_ESTIMATED_ADULT = (
    (18, 29, 15, 22, 17, 24),
    (30, 39, 14, 21, 16, 23),
    (40, 49, 12, 19, 14, 21),
    (50, 59, 12, 19, 14, 21),
)


@dataclass(frozen=True)
class ChairStandResult:
    repetitions: int
    duration_seconds: int
    band: str
    norm_low: int | None
    norm_high: int | None
    source: str
    age: int
    sex: str


def _lookup(age: int, sex: str) -> tuple[int, int, str] | None:
    table = _RIKLI_JONES if age >= 60 else _ESTIMATED_ADULT
    source = "rikli_jones_1999" if age >= 60 else "demo_estimate_under_60"
    for low_age, high_age, w_low, w_high, m_low, m_high in table:
        if low_age <= age <= high_age:
            if sex == "female":
                return w_low, w_high, source
            if sex == "male":
                return m_low, m_high, source
            return None
    return None


def score_chair_stand(repetitions: int, age: int, sex: str) -> ChairStandResult:
    if repetitions < 0 or repetitions > 40:
        raise ValueError("repetitions")
    if age < 18 or age > 120:
        raise ValueError("age")

    found = _lookup(age, sex)
    if found is None:
        return ChairStandResult(
            repetitions=repetitions,
            duration_seconds=30,
            band="clinician_review",
            norm_low=None,
            norm_high=None,
            source="no_binary_norm",
            age=age,
            sex=sex,
        )

    norm_low, norm_high, source = found
    if repetitions < norm_low:
        band = "below_average"
    elif repetitions > norm_high:
        band = "above_average"
    else:
        band = "average"

    return ChairStandResult(
        repetitions=repetitions,
        duration_seconds=30,
        band=band,
        norm_low=norm_low,
        norm_high=norm_high,
        source=source,
        age=age,
        sex=sex,
    )
