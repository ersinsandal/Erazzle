import pytest

from app.engine.dates import year_difference
from app.engine.time_gap import score_time_gap


def test_exact_guess_scores_full_marks():
    result = score_time_gap(1994, 2020, 26)

    assert result["correct_gap"] == 26
    assert result["guess_years"] == 26
    assert result["error"] == 0
    assert result["raw_score"] == 100
    assert result["max_raw_score"] == 100
    assert result["normalized_score"] == 100
    assert result["is_exact"] is True
    assert result["feedback"] == "Exact match!"


def test_near_guess_applies_five_point_penalty_per_year():
    result = score_time_gap(1994, 2020, 23)

    assert result["correct_gap"] == 26
    assert result["error"] == 3
    assert result["raw_score"] == 85
    assert result["normalized_score"] == 85
    assert result["is_exact"] is False
    assert result["feedback"] != "Exact match!"


@pytest.mark.parametrize("guess_years", [6, 0, 60])
def test_error_of_twenty_or_more_floors_score_at_zero(guess_years):
    result = score_time_gap(1994, 2020, guess_years)

    assert result["error"] >= 20
    assert result["raw_score"] == 0
    assert result["normalized_score"] == 0
    assert result["is_exact"] is False


def test_swapping_event_years_gives_identical_gap_and_score():
    forward = score_time_gap(1994, 2020, 23)
    reversed_order = score_time_gap(2020, 1994, 23)

    assert reversed_order == forward
    assert reversed_order["correct_gap"] == 26
    assert reversed_order["raw_score"] == 85


def test_same_year_events_have_zero_gap_and_full_score_on_zero_guess():
    result = score_time_gap(2005, 2005, 0)

    assert result["correct_gap"] == 0
    assert result["error"] == 0
    assert result["raw_score"] == 100
    assert result["normalized_score"] == 100
    assert result["is_exact"] is True


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: score_time_gap does not validate guess_years; "
        "booleans, negative numbers, and floats are accepted and strings raise TypeError instead of ValueError."
    ),
)
@pytest.mark.parametrize("invalid_guess", [True, False, -1, 1.5, ""])
def test_score_time_gap_rejects_invalid_guess_values(invalid_guess):
    with pytest.raises(ValueError):
        score_time_gap(1994, 2020, invalid_guess)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: year_difference uses raw integer subtraction "
        "and counts a non-existent year 0 across the BCE/CE boundary (-1 to 1 returns 2 instead of 1)."
    ),
)
def test_year_difference_handles_bce_to_ce_without_year_zero():
    assert year_difference(-1, 1) == 1


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: year_difference accepts year 0 instead of raising ValueError "
        "(there is no year 0 in the historical calendar)."
    ),
)
@pytest.mark.parametrize("first_year, second_year", [(0, 10), (10, 0)])
def test_year_difference_rejects_year_zero(first_year, second_year):
    with pytest.raises(ValueError):
        year_difference(first_year, second_year)
