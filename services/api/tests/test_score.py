from app.screening.score import ScreeningAnswers, score_screening


def _answers(**overrides) -> ScreeningAnswers:
    base = dict(
        age=30,
        sex="male",
        height_cm=175,
        weight_kg=70,
        pain_week=1,
        pain_walk=0,
        pain_stairs=1,
        pain_rising=0,
        stiffness_minutes=0,
        stiffness_after_rest=0,
        crepitus=False,
        swelling=0,
        bony_tenderness=False,
        difficulty_squat=0,
        difficulty_kneel=0,
        difficulty_walk=0,
        giving_way=False,
        red_fever=False,
        red_sudden_swelling=False,
        red_injury=False,
        red_night_pain=False,
        red_cannot_bear_weight=False,
    )
    base.update(overrides)
    return ScreeningAnswers(**base)


def test_young_low_pain_stays_low_risk():
    result = score_screening(_answers())
    assert result.points == 1
    assert result.factors == [{"code": "pain", "points": 1}]
    assert result.risk_level == "low"
    assert result.recommendation == "self_care_recheck"
    assert result.acr_pattern is False
    assert result.bmi == 22.9


def test_older_woman_with_mechanical_pattern_is_high_and_needs_xray():
    result = score_screening(
        _answers(
            age=62,
            sex="female",
            height_cm=158,
            weight_kg=78,
            pain_week=3,
            pain_walk=2,
            pain_stairs=3,
            pain_rising=3,
            stiffness_minutes=15,
            stiffness_after_rest=2,
            crepitus=True,
            bony_tenderness=True,
            difficulty_squat=3,
            difficulty_kneel=3,
            difficulty_walk=2,
        )
    )
    assert result.bmi == 31.2
    assert result.acr_pattern is True
    assert result.acr_criteria_met == 4
    assert result.points == 18
    assert result.risk_level == "high"
    assert result.recommendation == "xray_recommended"
    codes = [item["code"] for item in result.factors]
    assert "age_50_plus" in codes
    assert "female_sex" in codes
    assert "bmi_30_plus" in codes
    assert "crepitus" in codes
    assert "brief_morning_stiffness" in codes


def test_overweight_band_is_separate_from_obesity():
    result = score_screening(_answers(age=52, sex="female", height_cm=160, weight_kg=70))
    assert result.bmi == 27.3
    assert {"code": "bmi_25_plus", "points": 1} in result.factors
    assert not any(item["code"] == "bmi_30_plus" for item in result.factors)


def test_red_flag_overrides_a_high_score_and_skips_the_usual_path():
    result = score_screening(
        _answers(
            age=70,
            sex="female",
            height_cm=155,
            weight_kg=85,
            pain_week=4,
            pain_walk=4,
            pain_stairs=4,
            pain_rising=4,
            crepitus=True,
            red_fever=True,
            red_sudden_swelling=True,
        )
    )
    assert result.points > 12
    assert result.red_flags == ["fever", "sudden_hot_swelling"]
    assert result.risk_level == "urgent"
    assert result.recommendation == "urgent_referral"
    assert "red_flags_skip_ai" in result.notes


def test_prolonged_stiffness_is_noted_and_scores_less_than_brief_stiffness():
    brief = score_screening(_answers(stiffness_minutes=20, pain_week=2))
    long = score_screening(_answers(stiffness_minutes=90, pain_week=2))
    assert brief.points > long.points
    assert "prolonged_stiffness_review" in long.notes
    assert {"code": "prolonged_morning_stiffness", "points": 1} in long.factors
