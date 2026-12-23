from app.engine.dates import year_difference

MAX_RAW_SCORE = 100
PENALTY_PER_YEAR = 5


def score_time_gap(first_year: int, second_year: int, guess_years: int) -> dict:
    correct_gap = year_difference(first_year, second_year)
    error = abs(correct_gap - guess_years)
    raw_score = max(0, MAX_RAW_SCORE - error * PENALTY_PER_YEAR)
    is_exact = error == 0

    if is_exact:
        feedback = "Exact match!"
    elif error == 1:
        feedback = "You were 1 year away."
    else:
        feedback = f"You were {error} years away."

    return {
        "correct_gap": correct_gap,
        "guess_years": guess_years,
        "error": error,
        "raw_score": raw_score,
        "max_raw_score": MAX_RAW_SCORE,
        "normalized_score": raw_score,
        "is_exact": is_exact,
        "feedback": feedback,
    }
