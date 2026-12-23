CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    mode TEXT NOT NULL,
    category TEXT NOT NULL,
    topic TEXT,
    difficulty TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'en',
    payload_json TEXT NOT NULL,
    origin TEXT NOT NULL,
    provider_model TEXT,
    created_at TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS games (
    id TEXT PRIMARY KEY,
    player_id TEXT NOT NULL,
    settings_json TEXT NOT NULL,
    status TEXT NOT NULL,
    current_round INTEGER NOT NULL DEFAULT 1,
    round_count INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS rounds (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL REFERENCES games(id),
    position INTEGER NOT NULL,
    question_id TEXT NOT NULL REFERENCES questions(id),
    presentation_json TEXT NOT NULL,
    answer_key_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    UNIQUE(game_id, position)
);

CREATE TABLE IF NOT EXISTS answers (
    id TEXT PRIMARY KEY,
    round_id TEXT NOT NULL UNIQUE REFERENCES rounds(id),
    answer_json TEXT NOT NULL,
    is_skipped INTEGER NOT NULL DEFAULT 0,
    raw_score INTEGER NOT NULL,
    max_raw_score INTEGER NOT NULL,
    normalized_score INTEGER NOT NULL,
    is_exact INTEGER NOT NULL DEFAULT 0,
    answered_at TEXT NOT NULL
);
