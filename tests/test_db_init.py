from app import create_app
from app.db import get_db


def test_db_init_command_creates_database_and_tables(tmp_path):
    db_path = tmp_path / "nested" / "erazzle_init.sqlite3"
    app = create_app({"TESTING": True, "DATABASE_PATH": str(db_path)})
    assert not db_path.exists()

    result = app.test_cli_runner().invoke(args=["db-init"])

    assert result.exit_code == 0
    assert result.output.strip() == "Initialized the database."
    assert db_path.is_file()

    with app.app_context():
        db = get_db()
        tables = {
            row["name"]
            for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        assert {"questions", "games"}.issubset(tables)

        question_columns = [
            row["name"]
            for row in db.execute("PRAGMA table_info(questions)").fetchall()
        ]
        assert question_columns == [
            "id",
            "mode",
            "category",
            "topic",
            "difficulty",
            "language",
            "payload_json",
            "origin",
            "provider_model",
            "created_at",
            "active",
        ]

        game_columns = [
            row["name"]
            for row in db.execute("PRAGMA table_info(games)").fetchall()
        ]
        assert game_columns == [
            "id",
            "player_id",
            "settings_json",
            "status",
            "current_round",
            "round_count",
            "created_at",
            "completed_at",
        ]


def test_get_db_enables_foreign_keys(app):
    with app.app_context():
        db = get_db()
        pragma_value = db.execute("PRAGMA foreign_keys").fetchone()[0]
        assert pragma_value == 1


def test_db_init_is_idempotent_and_preserves_existing_rows(app, runner):
    with app.app_context():
        db = get_db()
        db.execute(
            """
            INSERT INTO questions (
                id, mode, category, topic, difficulty, language,
                payload_json, origin, provider_model, created_at, active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "q-keep-1",
                "timeline",
                "history",
                "space",
                "medium",
                "en",
                '{"prompt": "Moon landing"}',
                "seed",
                None,
                "2026-01-01T00:00:00Z",
                1,
            ),
        )
        db.execute(
            """
            INSERT INTO games (
                id, player_id, settings_json, status,
                current_round, round_count, created_at, completed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "g-keep-1",
                "player-1",
                '{"mode": "timeline"}',
                "active",
                1,
                5,
                "2026-01-01T00:00:00Z",
                None,
            ),
        )
        db.commit()

    result = runner.invoke(args=["db-init"])
    assert result.exit_code == 0
    assert result.output.strip() == "Initialized the database."

    with app.app_context():
        db = get_db()
        question = db.execute(
            "SELECT id, category FROM questions WHERE id = ?", ("q-keep-1",)
        ).fetchone()
        game = db.execute(
            "SELECT id, player_id FROM games WHERE id = ?", ("g-keep-1",)
        ).fetchone()

        assert question is not None
        assert question["category"] == "history"
        assert game is not None
        assert game["player_id"] == "player-1"


def test_questions_and_games_parameterized_insert_and_select(app):
    with app.app_context():
        db = get_db()
        db.execute(
            """
            INSERT INTO questions (
                id, mode, category, topic, difficulty,
                payload_json, origin, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "q-1",
                "year",
                "science",
                "physics",
                "easy",
                '{"year": 1905}',
                "seed",
                "2026-01-02T12:00:00Z",
            ),
        )
        db.execute(
            """
            INSERT INTO games (
                id, player_id, settings_json, status,
                round_count, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "g-1",
                "player-42",
                '{"round_count": 10}',
                "in_progress",
                10,
                "2026-01-02T12:00:00Z",
            ),
        )
        db.commit()

        question = db.execute(
            """
            SELECT id, mode, category, topic, difficulty, language,
                   payload_json, origin, provider_model, created_at, active
            FROM questions
            WHERE id = ?
            """,
            ("q-1",),
        ).fetchone()
        assert dict(question) == {
            "id": "q-1",
            "mode": "year",
            "category": "science",
            "topic": "physics",
            "difficulty": "easy",
            "language": "en",
            "payload_json": '{"year": 1905}',
            "origin": "seed",
            "provider_model": None,
            "created_at": "2026-01-02T12:00:00Z",
            "active": 1,
        }

        game = db.execute(
            """
            SELECT id, player_id, settings_json, status,
                   current_round, round_count, created_at, completed_at
            FROM games
            WHERE id = ?
            """,
            ("g-1",),
        ).fetchone()
        assert dict(game) == {
            "id": "g-1",
            "player_id": "player-42",
            "settings_json": '{"round_count": 10}',
            "status": "in_progress",
            "current_round": 1,
            "round_count": 10,
            "created_at": "2026-01-02T12:00:00Z",
            "completed_at": None,
        }
