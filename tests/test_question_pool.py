from app.db import (
    count_available_questions,
    find_saved_questions,
    get_db,
    normalize_topic,
    save_question,
)


def _insert_game_and_round(db, game_id, player_id, round_id, question_id, position=1):
    existing_game = db.execute(
        "SELECT id FROM games WHERE id = ?",
        (game_id,),
    ).fetchone()
    if existing_game is None:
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
                '{"mode": "time_gap"}',
                "active",
                1,
                5,
                "2026-01-02T12:00:00Z",
            ),
        )

    db.execute(
        """
        INSERT INTO rounds (
            id, game_id, position, question_id,
            presentation_json, answer_key_json, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            round_id,
            game_id,
            position,
            question_id,
            "{}",
            "{}",
            "completed",
        ),
    )
    db.commit()


def test_normalize_topic_handles_whitespace_case_and_empty():
    assert normalize_topic(None) is None
    assert normalize_topic("") is None
    assert normalize_topic("   \t\n  ") is None
    assert normalize_topic("  Space   Exploration ") == "space exploration"
    assert normalize_topic("World\tWar   II") == "world war ii"


def test_save_and_find_saved_questions_round_trip_and_topic_isolation(app):
    with app.app_context():
        db = get_db()
        space_payload = {
            "prompt": "Estimate the years between Sputnik 1 and Apollo 11.",
            "events": ["Sputnik 1", "Apollo 11"],
            "answer_years": 12,
        }
        general_payload = {
            "prompt": "Estimate the years between the printing press and the telescope.",
            "events": ["Printing press", "Telescope"],
            "answer_years": 168,
        }

        space_id = save_question(
            db,
            mode="time_gap",
            category="science",
            difficulty="medium",
            payload=space_payload,
            origin="ai",
            topic="  Space   Exploration ",
            language="en",
            provider_model="gpt-4.1-mini",
            question_id="q-space-1",
        )
        general_id = save_question(
            db,
            mode="time_gap",
            category="science",
            difficulty="medium",
            payload=general_payload,
            origin="seed",
            topic=None,
        )
        # Non-matching mode/category/difficulty/language rows should not leak into results.
        save_question(
            db,
            mode="classic_timeline",
            category="science",
            difficulty="medium",
            payload={"items": []},
            origin="seed",
            topic="space exploration",
        )
        save_question(
            db,
            mode="time_gap",
            category="history",
            difficulty="medium",
            payload={"answer_years": 5},
            origin="seed",
            topic="space exploration",
        )
        save_question(
            db,
            mode="time_gap",
            category="science",
            difficulty="hard",
            payload={"answer_years": 9},
            origin="seed",
            topic="space exploration",
        )

        assert space_id == "q-space-1"
        assert isinstance(general_id, str) and len(general_id) > 0

        topic_matches = find_saved_questions(
            db,
            mode="time_gap",
            category="science",
            difficulty="medium",
            topic="space exploration",
        )
        assert len(topic_matches) == 1
        item = topic_matches[0]
        assert set(item.keys()) == {
            "id",
            "mode",
            "category",
            "topic",
            "difficulty",
            "language",
            "payload",
            "origin",
            "provider_model",
            "created_at",
            "active",
        }
        assert item["id"] == "q-space-1"
        assert item["mode"] == "time_gap"
        assert item["category"] == "science"
        assert item["topic"] == "space exploration"
        assert item["difficulty"] == "medium"
        assert item["language"] == "en"
        assert item["payload"] == space_payload
        assert item["origin"] == "ai"
        assert item["provider_model"] == "gpt-4.1-mini"
        assert item["created_at"].endswith("Z")
        assert item["active"] == 1

        # Querying with unnormalized topic matches the same row.
        messy_topic_matches = find_saved_questions(
            db,
            mode="time_gap",
            category="science",
            difficulty="medium",
            topic="  SPACE   exploration  ",
        )
        assert [row["id"] for row in messy_topic_matches] == ["q-space-1"]

        # topic=None (and blank topic) must only return rows with topic IS NULL.
        general_matches = find_saved_questions(
            db,
            mode="time_gap",
            category="science",
            difficulty="medium",
            topic=None,
        )
        assert [row["id"] for row in general_matches] == [general_id]
        assert general_matches[0]["topic"] is None
        assert general_matches[0]["payload"] == general_payload

        blank_topic_matches = find_saved_questions(
            db,
            mode="time_gap",
            category="science",
            difficulty="medium",
            topic="   ",
        )
        assert [row["id"] for row in blank_topic_matches] == [general_id]


def test_inactive_questions_are_excluded(app):
    with app.app_context():
        db = get_db()
        active_id = save_question(
            db,
            mode="classic_timeline",
            category="mixed",
            difficulty="easy",
            payload={"items": ["A", "B"]},
            origin="seed",
            question_id="q-active",
        )
        inactive_id = save_question(
            db,
            mode="classic_timeline",
            category="mixed",
            difficulty="easy",
            payload={"items": ["C", "D"]},
            origin="seed",
            question_id="q-inactive",
        )
        db.execute("UPDATE questions SET active = 0 WHERE id = ?", (inactive_id,))
        db.commit()

        results = find_saved_questions(
            db,
            mode="classic_timeline",
            category="mixed",
            difficulty="easy",
        )
        assert [row["id"] for row in results] == [active_id]

        counts = count_available_questions(
            db,
            mode="classic_timeline",
            category="mixed",
            difficulty="easy",
        )
        assert counts == {"available_total": 1, "available_unseen": 1}


def test_per_player_seen_unseen_filtering_and_limit(app):
    with app.app_context():
        db = get_db()
        q1 = save_question(
            db,
            mode="time_gap",
            category="mixed",
            difficulty="medium",
            payload={"n": 1},
            origin="seed",
            question_id="q-1",
        )
        q2 = save_question(
            db,
            mode="time_gap",
            category="mixed",
            difficulty="medium",
            payload={"n": 2},
            origin="seed",
            question_id="q-2",
        )
        q3 = save_question(
            db,
            mode="time_gap",
            category="mixed",
            difficulty="medium",
            payload={"n": 3},
            origin="seed",
            question_id="q-3",
        )

        # Player A sees q1 (in two games) and q2.
        _insert_game_and_round(db, "g-a1", "player-a", "r-a1", q1, position=1)
        _insert_game_and_round(db, "g-a1", "player-a", "r-a2", q2, position=2)
        _insert_game_and_round(db, "g-a2", "player-a", "r-a3", q1, position=1)

        unseen_a = find_saved_questions(
            db,
            mode="time_gap",
            category="mixed",
            difficulty="medium",
            player_id="player-a",
            include_seen=False,
        )
        assert [row["id"] for row in unseen_a] == [q3]

        all_a = find_saved_questions(
            db,
            mode="time_gap",
            category="mixed",
            difficulty="medium",
            player_id="player-a",
            include_seen=True,
        )
        assert {row["id"] for row in all_a} == {q1, q2, q3}

        # Player B has not played any of these questions yet.
        unseen_b = find_saved_questions(
            db,
            mode="time_gap",
            category="mixed",
            difficulty="medium",
            player_id="player-b",
            include_seen=False,
        )
        assert {row["id"] for row in unseen_b} == {q1, q2, q3}

        limited_b = find_saved_questions(
            db,
            mode="time_gap",
            category="mixed",
            difficulty="medium",
            player_id="player-b",
            include_seen=False,
            limit=2,
        )
        assert len(limited_b) == 2


def test_count_available_questions_reports_total_and_unseen(app):
    with app.app_context():
        db = get_db()
        q1 = save_question(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            payload={"clue": 1},
            origin="seed",
            topic="Ancient Rome",
            question_id="q-rome-1",
        )
        q2 = save_question(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            payload={"clue": 2},
            origin="seed",
            topic="  ancient   rome ",
            question_id="q-rome-2",
        )
        q3 = save_question(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            payload={"clue": 3},
            origin="seed",
            topic="ancient rome",
            question_id="q-rome-3",
        )
        inactive_q = save_question(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            payload={"clue": 4},
            origin="seed",
            topic="ancient rome",
            question_id="q-rome-inactive",
        )
        save_question(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            payload={"clue": 5},
            origin="seed",
            topic=None,
            question_id="q-general",
        )
        db.execute("UPDATE questions SET active = 0 WHERE id = ?", (inactive_q,))
        db.commit()

        _insert_game_and_round(db, "g-p1", "player-1", "r-p1-1", q1, position=1)
        _insert_game_and_round(db, "g-p1", "player-1", "r-p1-2", q2, position=2)

        assert count_available_questions(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            topic="  ANCIENT   Rome ",
        ) == {"available_total": 3, "available_unseen": 3}

        assert count_available_questions(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            topic="ancient rome",
            player_id="player-1",
        ) == {"available_total": 3, "available_unseen": 1}

        assert count_available_questions(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            topic="ancient rome",
            player_id="player-2",
        ) == {"available_total": 3, "available_unseen": 3}

        # General pool (topic=None) is counted separately from custom topics.
        assert count_available_questions(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            topic=None,
            player_id="player-1",
        ) == {"available_total": 1, "available_unseen": 1}

        # Mark the last remaining unseen Rome question as seen for player-1.
        _insert_game_and_round(db, "g-p1", "player-1", "r-p1-3", q3, position=3)
        assert count_available_questions(
            db,
            mode="paradox",
            category="history",
            difficulty="hard",
            topic="ancient rome",
            player_id="player-1",
        ) == {"available_total": 3, "available_unseen": 0}
