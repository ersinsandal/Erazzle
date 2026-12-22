from flask import Blueprint, jsonify

from app.catalog import get_catalog

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    return (
        "<!doctype html>"
        "<html lang=\"en\">"
        "<head><meta charset=\"utf-8\"><title>ERAZZLE — Time Travel & Trivia Game</title></head>"
        "<body><h1>ERAZZLE — Time Travel & Trivia Game</h1></body>"
        "</html>",
        200,
        {"Content-Type": "text/html; charset=utf-8"},
    )


@bp.get("/api/catalog")
def catalog():
    return jsonify(get_catalog())
