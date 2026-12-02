from app.care.plans import build_plan


def test_plan_language_grade_and_weight_band():
    plan = build_plan("hi", grade=2, bmi=31.2, patient_name="आशा", doctor_name="Meera Fernando")
    assert plan["language"] == "hi"
    assert plan["kind"] == "exercise"
    assert "केलग्रेन–लॉरेंस 2" in plan["summary"]
    assert "आशा" in plan["summary"]
    assert any(item["id"] == "wall_squat" for item in plan["exercises"])
    assert "वज़न" in plan["weight_guidance"]
    assert plan["prayer"]
    assert plan["floor_sitting"]
    assert plan["squatting"]


def test_severe_grade_drops_the_wall_squat_and_softens_the_dose():
    plan = build_plan("en", grade=4, bmi=22.0, patient_name="Priya", doctor_name="Meera Fernando")
    ids = [item["id"] for item in plan["exercises"]]
    assert "wall_squat" not in ids
    sit = next(item for item in plan["exercises"] if item["id"] == "sit_to_stand")
    assert "settled" in sit["dose"]
    assert "steady range" in plan["weight_guidance"]


def test_arabic_referral_has_no_exercise_list():
    plan = build_plan(
        "ar",
        grade=3,
        bmi=None,
        patient_name="ليلى",
        doctor_name="Meera Fernando",
        doctor_note="راجع العيادة هذا الأسبوع",
        kind="referral",
    )
    assert plan["language"] == "ar"
    assert plan["kind"] == "referral"
    assert plan["exercises"] == []
    assert "Meera Fernando" in plan["summary"]
    assert plan["doctor_note"] == "راجع العيادة هذا الأسبوع"


def test_unknown_language_falls_back_to_english():
    plan = build_plan("ta", grade=1, bmi=18.0, patient_name="A", doctor_name="B")
    assert plan["language"] == "en"
    assert "under 18.5" in plan["weight_guidance"]
