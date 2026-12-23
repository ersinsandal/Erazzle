import random

POINTS_PER_POSITION = 10


def get_correct_order(events: list[dict]) -> list[str]:
    ordered_events = sorted(events, key=lambda event: event["year"])
    return [event["id"] for event in ordered_events]


def shuffle_cards(
    events: list[dict], rng: random.Random | None = None
) -> list[dict]:
    shuffled = list(events)
    if len(shuffled) < 2:
        return shuffled

    shuffler = rng if rng is not None else random
    correct_order = get_correct_order(events)

    for _ in range(20):
        shuffler.shuffle(shuffled)
        if [event["id"] for event in shuffled] != correct_order:
            return shuffled

    # Deterministic fallback when repeated shuffles still match the answer.
    shuffled[0], shuffled[1] = shuffled[1], shuffled[0]
    return shuffled


def score_timeline(events: list[dict], submitted_ids: list[str]) -> dict:
    correct_order = get_correct_order(events)
    submitted_order = list(submitted_ids)
    total_cards = len(events)
    correct_positions = sum(
        1
        for expected_id, submitted_id in zip(correct_order, submitted_order)
        if expected_id == submitted_id
    )
    raw_score = correct_positions * POINTS_PER_POSITION
    max_raw_score = total_cards * POINTS_PER_POSITION
    normalized_score = (
        round((raw_score / max_raw_score) * 100) if max_raw_score > 0 else 0
    )
    is_exact = correct_positions == total_cards

    if is_exact:
        feedback = "Perfect chronological order!"
    else:
        feedback = f"{correct_positions} of {total_cards} cards in the right position."

    return {
        "correct_order": correct_order,
        "submitted_order": submitted_order,
        "correct_positions": correct_positions,
        "total_cards": total_cards,
        "raw_score": raw_score,
        "max_raw_score": max_raw_score,
        "normalized_score": normalized_score,
        "is_exact": is_exact,
        "feedback": feedback,
    }
