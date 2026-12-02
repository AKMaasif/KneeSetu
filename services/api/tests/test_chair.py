import pytest

from app.screening.chair import score_chair_stand


def test_rikli_jones_band_for_a_woman_in_her_seventies():
    below = score_chair_stand(9, 72, "female")
    assert below.band == "below_average"
    assert below.norm_low == 10
    assert below.norm_high == 15
    assert below.source == "rikli_jones_1999"
    assert below.duration_seconds == 30

    average = score_chair_stand(12, 72, "female")
    assert average.band == "average"

    above = score_chair_stand(16, 72, "female")
    assert above.band == "above_average"


def test_man_aged_sixty_uses_the_published_table_not_the_estimate():
    result = score_chair_stand(13, 60, "male")
    assert result.source == "rikli_jones_1999"
    assert result.norm_low == 14
    assert result.band == "below_average"


def test_under_sixty_is_labelled_as_an_estimate():
    result = score_chair_stand(10, 58, "female")
    assert result.source == "demo_estimate_under_60"
    assert result.norm_low == 12
    assert result.norm_high == 19
    assert result.band == "below_average"

    inside = score_chair_stand(14, 54, "female")
    assert inside.band == "average"


def test_sex_outside_the_published_split_is_left_for_a_clinician():
    result = score_chair_stand(15, 68, "other")
    assert result.band == "clinician_review"
    assert result.norm_low is None
    assert result.source == "no_binary_norm"


def test_implausible_counts_are_rejected():
    with pytest.raises(ValueError):
        score_chair_stand(41, 70, "female")
    with pytest.raises(ValueError):
        score_chair_stand(-1, 70, "female")
