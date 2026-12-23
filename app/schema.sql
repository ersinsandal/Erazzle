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
