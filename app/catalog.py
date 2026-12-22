MODES = [
    {
        "id": "time_traveler",
        "name": "Time Traveler",
        "description": "Read an eyewitness clue from the past and identify the historical event or year.",
    },
    {
        "id": "paradox",
        "name": "Paradox",
        "description": "Spot the anachronism that does not belong in a given historical era.",
    },
    {
        "id": "time_gap",
        "name": "Time Gap",
        "description": "Estimate how many years separate two historical events.",
    },
    {
        "id": "classic_timeline",
        "name": "Classic Timeline",
        "description": "Place historical events in the right chronological order along the timeline.",
    },
]

CATEGORIES = [
    {"id": "mixed", "name": "Mixed"},
    {"id": "history", "name": "History"},
    {"id": "technology", "name": "Technology"},
    {"id": "science", "name": "Science"},
    {"id": "cinema", "name": "Cinema"},
    {"id": "sports", "name": "Sports"},
    {"id": "games", "name": "Games"},
]

DIFFICULTIES = [
    {"id": "easy", "name": "Easy"},
    {"id": "medium", "name": "Medium"},
    {"id": "hard", "name": "Hard"},
]

ROUND_OPTIONS = [5, 10, 20]

DEFAULTS = {
    "category": "mixed",
    "difficulty": "medium",
    "round_count": 10,
}

LANGUAGE = "en"


def get_catalog():
    return {
        "modes": [dict(mode) for mode in MODES],
        "categories": [dict(category) for category in CATEGORIES],
        "difficulties": [dict(difficulty) for difficulty in DIFFICULTIES],
        "round_options": list(ROUND_OPTIONS),
        "defaults": dict(DEFAULTS),
        "language": LANGUAGE,
    }
