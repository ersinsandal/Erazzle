from flask import Blueprint, jsonify, render_template

from app.catalog import get_catalog

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    return render_template("index.html", modes=get_catalog()["modes"])


@bp.get("/api/catalog")
def catalog():
    return jsonify(get_catalog())
