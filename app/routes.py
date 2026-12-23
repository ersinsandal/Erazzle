from flask import Blueprint, jsonify, render_template, request
from markupsafe import escape

from app.catalog import get_catalog
from app.session import get_or_create_player_id

bp = Blueprint("main", __name__)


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
