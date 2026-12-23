import random

import pytest

from app.engine.classic_timeline import get_correct_order, score_timeline, shuffle_cards


def _make_events(years: list[int]) -> list[dict]:
    return [
        {"id": f"ev-{index}", "title": f"Event {index}", "year": year}
        for index, year in enumerate(years, start=1)
    ]


def test_all_four_positions_correct_scores_full_marks():
    events = _make_events([1969, 1989, 1994, 2020])
    # Pass unsorted input to ensure scoring resolves chronological order internally.
    unsorted_events = [events[2], events[0], events[3], events[1]]
    submitted = ["ev-1", "ev-2", "ev-3", "ev-4"]

    result = score_timeline(unsorted_events, submitted)

    assert result["correct_order"] == ["ev-1", "ev-2", "ev-3", "ev-4"]
    assert result["correct_positions"] == 4
    assert result["total_cards"] == 4
    assert result["raw_score"] == 40
    assert result["max_raw_score"] == 40
    assert result["normalized_score"] == 100
    assert result["is_exact"] is True


def test_first_two_swapped_scores_half_marks():
    events = _make_events([1969, 1989, 1994, 2020])
    submitted = ["ev-2", "ev-1", "ev-3", "ev-4"]

    result = score_timeline(events, submitted)

    assert result["correct_positions"] == 2
    assert result["raw_score"] == 20
    assert result["max_raw_score"] == 40
    assert result["normalized_score"] == 50
    assert result["is_exact"] is False


def test_three_of_five_correct_scores_sixty_percent():
    events = _make_events([1914, 1945, 1969, 1989, 2001])
    submitted = ["ev-1", "ev-2", "ev-3", "ev-5", "ev-4"]

    result = score_timeline(events, submitted)

    assert result["correct_positions"] == 3
    assert result["raw_score"] == 30
    assert result["max_raw_score"] == 50
    assert result["normalized_score"] == 60
    assert result["is_exact"] is False


def test_one_of_six_correct_rounds_to_seventeen():
    events = _make_events([1900, 1920, 1940, 1960, 1980, 2000])
    submitted = ["ev-1", "ev-3", "ev-4", "ev-5", "ev-6", "ev-2"]

    result = score_timeline(events, submitted)

    assert result["correct_positions"] == 1
    assert result["raw_score"] == 10
    assert result["max_raw_score"] == 60
    assert result["normalized_score"] == 17
    assert result["is_exact"] is False


def test_shuffle_cards_differs_from_answer_is_deterministic_and_does_not_mutate():
    events = _make_events([1969, 1989, 1994, 2020])
    original_snapshot = [dict(event) for event in events]
    correct_order = get_correct_order(events)

    for seed in [0, 1, 7, 42, 99, 2026]:
        first_run = shuffle_cards(events, rng=random.Random(seed))
        second_run = shuffle_cards(events, rng=random.Random(seed))

        first_ids = [event["id"] for event in first_run]
        second_ids = [event["id"] for event in second_run]

        assert first_ids != correct_order
        assert first_ids == second_ids
        assert sorted(first_ids) == sorted(correct_order)

    assert events == original_snapshot


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: score_timeline uses zip() without validating submitted_ids, "
        "so missing card IDs are silently scored instead of raising ValueError."
    ),
)
def test_score_timeline_rejects_missing_card_ids():
    events = _make_events([1969, 1989, 1994, 2020])

    with pytest.raises(ValueError):
        score_timeline(events, ["ev-1", "ev-2", "ev-3"])


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: score_timeline does not check for duplicate card IDs in submitted_ids "
        "and silently scores them instead of raising ValueError."
    ),
)
def test_score_timeline_rejects_duplicate_card_ids():
    events = _make_events([1969, 1989, 1994, 2020])

    with pytest.raises(ValueError):
        score_timeline(events, ["ev-1", "ev-1", "ev-3", "ev-4"])


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: get_correct_order accepts duplicate event years, "
        "making the expected chronological order ambiguous instead of raising ValueError."
    ),
)
def test_get_correct_order_rejects_same_year_events():
    events = _make_events([1969, 1989, 1989, 2020])

    with pytest.raises(ValueError):
        get_correct_order(events)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: score_timeline accepts events sharing the exact same year "
        "instead of raising ValueError."
    ),
)
def test_score_timeline_rejects_same_year_events():
    events = _make_events([1969, 1989, 1989, 2020])

    with pytest.raises(ValueError):
        score_timeline(events, ["ev-1", "ev-2", "ev-3", "ev-4"])


@pytest.mark.xfail(
    strict=True,
    reason=(
        "QA finding for Role G: score_timeline uses Python's round() (banker's round-half-to-even), "
        "producing 12 instead of 13 on the 12.5% (1 of 8) half-up boundary."
    ),
)
def test_score_timeline_uses_half_up_rounding_on_point_five_boundary():
    events = _make_events([1910, 1920, 1930, 1940, 1950, 1960, 1970, 1980])
    submitted = ["ev-1", "ev-3", "ev-4", "ev-5", "ev-6", "ev-7", "ev-8", "ev-2"]

    result = score_timeline(events, submitted)

    assert result["correct_positions"] == 1
    assert result["raw_score"] == 10
    assert result["max_raw_score"] == 80
    assert result["normalized_score"] == 13
