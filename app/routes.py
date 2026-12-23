from datetime import datetime, timezone
import json
import secrets

from flask import Blueprint, current_app, jsonify, render_template, request
from markupsafe import escape

from app.catalog import get_catalog
from app.db import get_db
from app.session import get_or_create_player_id

bp = Blueprint("main", __name__)


def _error_response(code, message, status, details=None):
    error = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return jsonify({"error": error}), status


def _normalize_topic(raw_topic):
    if raw_topic is None:
        return None
    cleaned = " ".join(raw_topic.split())
    return cleaned or None


def _count_available_questions(mode, category, topic, difficulty, language):
    db = get_db()
    if topic is None:
        row = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM questions
            WHERE active = 1
              AND mode = ?
              AND category = ?
              AND difficulty = ?
              AND language = ?
              AND topic IS NULL
            """,
            (mode, category, difficulty, language),
        ).fetchone()
    else:
        row = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM questions
            WHERE active = 1
              AND mode = ?
              AND category = ?
              AND difficulty = ?
              AND language = ?
              AND LOWER(TRIM(topic)) = LOWER(?)
            """,
            (mode, category, difficulty, language, topic),
        ).fetchone()
    return int(row["total"])


@bp.get("/")
def index():
    get_or_create_player_id()
    return render_template("index.html", modes=get_catalog()["modes"])


@bp.get("/play/setup")
def play_setup():
    get_or_create_player_id()
    requested_mode = request.args.get("mode")
    known_modes = {mode["id"]: mode for mode in get_catalog()["modes"]}
    selected_mode = known_modes.get(requested_mode)

    if selected_mode:
        mode_summary = f"Selected mode: {escape(selected_mode['name'])} ({escape(selected_mode['id'])})"
    elif requested_mode:
        mode_summary = f"Unknown mode: {escape(requested_mode)}"
    else:
        mode_summary = "No mode selected."

    return (
        "<!doctype html>"
        '<html lang="en">'
        '<head><meta charset="utf-8"><title>Erazzle Setup</title></head>'
        "<body>"
        "<h1>Game Setup</h1>"
        f"<p>{mode_summary}</p>"
        "</body>"
        "</html>"
    )


@bp.get("/games/<game_id>")
def game_page(game_id):
    get_or_create_player_id()
    safe_game_id = escape(game_id)
    return (
        "<!doctype html>"
        '<html lang="en">'
        '<head><meta charset="utf-8"><title>Erazzle Game</title></head>'
        "<body>"
        "<h1>Game Session</h1>"
        f"<p>Game ID: {safe_game_id}</p>"
        "</body>"
        "</html>"
    )


@bp.get("/api/catalog")
def catalog():
    return jsonify(get_catalog())


@bp.get("/api/content/availability")
def content_availability():
    catalog_data = get_catalog()
    defaults = catalog_data["defaults"]
    valid_modes = {item["id"] for item in catalog_data["modes"]}
    valid_categories = {item["id"] for item in catalog_data["categories"]}
    valid_difficulties = {item["id"] for item in catalog_data["difficulties"]}
    supported_language = catalog_data["language"]

    mode = request.args.get("mode")
    category = request.args.get("category", defaults["category"])
    difficulty = request.args.get("difficulty", defaults["difficulty"])
    language = request.args.get("language", supported_language)
    topic = _normalize_topic(request.args.get("topic"))

    if not mode or mode not in valid_modes:
        return _error_response("INVALID_INPUT", "A valid mode is required.", 400)
    if category not in valid_categories:
        return _error_response("INVALID_INPUT", "Invalid category.", 400)
    if difficulty not in valid_difficulties:
        return _error_response("INVALID_INPUT", "Invalid difficulty.", 400)
    if language != supported_language:
        return _error_response("INVALID_INPUT", "Unsupported language.", 400)

    available_total = _count_available_questions(
        mode=mode,
        category=category,
        topic=topic,
        difficulty=difficulty,
        language=language,
    )

    return jsonify(
        {
            "mode": mode,
            "category": category,
            "topic": topic,
            "difficulty": difficulty,
            "language": language,
            "available_total": available_total,
            "available_unseen": available_total,
        }
    )


@bp.post("/api/games")
def create_game():
    player_id = get_or_create_player_id()

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error_response("INVALID_INPUT", "Request body must be a JSON object.", 400)

    catalog_data = get_catalog()
    defaults = catalog_data["defaults"]
    valid_modes = {item["id"] for item in catalog_data["modes"]}
    valid_categories = {item["id"] for item in catalog_data["categories"]}
    valid_difficulties = {item["id"] for item in catalog_data["difficulties"]}
    supported_language = catalog_data["language"]
    max_rounds = current_app.config["MAX_ROUNDS"]

    mode = payload.get("mode")
    if not isinstance(mode, str) or mode not in valid_modes:
        return _error_response("INVALID_INPUT", "A valid mode is required.", 400)

    category = payload.get("category", defaults["category"])
    if not isinstance(category, str) or category not in valid_categories:
        return _error_response("INVALID_INPUT", "Invalid category.", 400)

    raw_topic = payload.get("topic")
    if raw_topic is not None and not isinstance(raw_topic, str):
        return _error_response("INVALID_INPUT", "Topic must be a string.", 400)
    topic = _normalize_topic(raw_topic)
    if topic is not None and not (3 <= len(topic) <= 120):
        return _error_response(
            "INVALID_INPUT",
            "Topic must be between 3 and 120 characters.",
            400,
        )

    difficulty = payload.get("difficulty", defaults["difficulty"])
    if not isinstance(difficulty, str) or difficulty not in valid_difficulties:
        return _error_response("INVALID_INPUT", "Invalid difficulty.", 400)

    round_count = payload.get("round_count", defaults["round_count"])
    if isinstance(round_count, bool) or not isinstance(round_count, int):
        return _error_response("INVALID_INPUT", "round_count must be an integer.", 400)
    if not (1 <= round_count <= max_rounds):
        return _error_response(
            "INVALID_INPUT",
            f"round_count must be between 1 and {max_rounds}.",
            400,
        )

    language = payload.get("language", supported_language)
    if not isinstance(language, str) or language != supported_language:
        return _error_response("INVALID_INPUT", "Only 'en' language is supported.", 400)

    available_total = _count_available_questions(
        mode=mode,
        category=category,
        topic=topic,
        difficulty=difficulty,
        language=language,
    )
    if available_total < round_count:
        return _error_response(
            "INSUFFICIENT_CONTENT",
            "Not enough matching questions available for this game.",
            409,
            details={
                "requested": round_count,
                "available_total": available_total,
                "available_unseen": available_total,
            },
        )

    settings = {
        "mode": mode,
        "category": category,
        "topic": topic,
        "difficulty": difficulty,
        "round_count": round_count,
        "language": language,
    }
    game_id = f"gm_{secrets.token_hex(8)}"
    created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    db = get_db()
    db.execute(
        """
        INSERT INTO games (
            id, player_id, settings_json, status,
            current_round, round_count, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            game_id,
            player_id,
            json.dumps(settings),
            "active",
            1,
            round_count,
            created_at,
        ),
    )
    db.commit()

    return (
        jsonify(
            {
                "game_id": game_id,
                "status": "active",
                "round_count": round_count,
                "settings": settings,
            }
        ),
        201,
    )
