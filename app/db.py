from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
import sqlite3

import click
from flask import current_app, g
from flask.cli import with_appcontext


def get_db():
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        if str(db_path) != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn

    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as schema_file:
        db.executescript(schema_file.read().decode("utf-8"))


def normalize_topic(topic):
    if topic is None:
        return None
    normalized = " ".join(str(topic).split()).lower()
    return normalized or None


def save_question(
    db,
    mode,
    category,
    difficulty,
    payload,
    origin,
    topic=None,
    language="en",
    provider_model=None,
    question_id=None,
):
    resolved_id = question_id or f"q_{secrets.token_hex(8)}"
    normalized_topic = normalize_topic(topic)
    created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    db.execute(
        """
        INSERT INTO questions (
            id, mode, category, topic, difficulty, language,
            payload_json, origin, provider_model, created_at, active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            resolved_id,
            mode,
            category,
            normalized_topic,
            difficulty,
            language,
            json.dumps(payload),
            origin,
            provider_model,
            created_at,
        ),
    )
    db.commit()
    return resolved_id


def _build_question_filter_clause(
    mode,
    category,
    difficulty,
    topic,
    language,
    player_id=None,
    include_seen=True,
):
    clauses = [
        "q.active = 1",
        "q.mode = ?",
        "q.category = ?",
        "q.difficulty = ?",
        "q.language = ?",
    ]
    params = [mode, category, difficulty, language]

    normalized_topic = normalize_topic(topic)
    if normalized_topic is None:
        clauses.append("q.topic IS NULL")
    else:
        clauses.append("q.topic = ?")
        params.append(normalized_topic)

    if player_id and not include_seen:
        clauses.append(
            """
            NOT EXISTS (
                SELECT 1
                FROM rounds AS r
                INNER JOIN games AS g ON g.id = r.game_id
                WHERE r.question_id = q.id
                  AND g.player_id = ?
            )
            """.strip()
        )
        params.append(player_id)

    return " AND ".join(clauses), params


def _row_to_question_dict(row):
    return {
        "id": row["id"],
        "mode": row["mode"],
        "category": row["category"],
        "topic": row["topic"],
        "difficulty": row["difficulty"],
        "language": row["language"],
        "payload": json.loads(row["payload_json"]),
        "origin": row["origin"],
        "provider_model": row["provider_model"],
        "created_at": row["created_at"],
        "active": row["active"],
    }


def find_saved_questions(
    db,
    mode,
    category="mixed",
    difficulty="medium",
    topic=None,
    language="en",
    player_id=None,
    include_seen=False,
    limit=None,
):
    where_clause, params = _build_question_filter_clause(
        mode=mode,
        category=category,
        difficulty=difficulty,
        topic=topic,
        language=language,
        player_id=player_id,
        include_seen=include_seen,
    )
    query = f"""
        SELECT
            q.id,
            q.mode,
            q.category,
            q.topic,
            q.difficulty,
            q.language,
            q.payload_json,
            q.origin,
            q.provider_model,
            q.created_at,
            q.active
        FROM questions AS q
        WHERE {where_clause}
        ORDER BY q.created_at ASC, q.id ASC
    """
    if limit is not None:
        query += "\nLIMIT ?"
        params.append(int(limit))

    rows = db.execute(query, params).fetchall()
    return [_row_to_question_dict(row) for row in rows]


def count_available_questions(
    db,
    mode,
    category="mixed",
    difficulty="medium",
    topic=None,
    language="en",
    player_id=None,
):
    total_where, total_params = _build_question_filter_clause(
        mode=mode,
        category=category,
        difficulty=difficulty,
        topic=topic,
        language=language,
        player_id=None,
        include_seen=True,
    )
    total_row = db.execute(
        f"SELECT COUNT(*) AS total FROM questions AS q WHERE {total_where}",
        total_params,
    ).fetchone()
    available_total = int(total_row["total"])

    if not player_id:
        return {
            "available_total": available_total,
            "available_unseen": available_total,
        }

    unseen_where, unseen_params = _build_question_filter_clause(
        mode=mode,
        category=category,
        difficulty=difficulty,
        topic=topic,
        language=language,
        player_id=player_id,
        include_seen=False,
    )
    unseen_row = db.execute(
        f"SELECT COUNT(*) AS total FROM questions AS q WHERE {unseen_where}",
        unseen_params,
    ).fetchone()
    available_unseen = int(unseen_row["total"])

    return {
        "available_total": available_total,
        "available_unseen": available_unseen,
    }


@click.command("db-init")
@with_appcontext
def db_init_command():
    init_db()
    click.echo("Initialized the database.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(db_init_command)
