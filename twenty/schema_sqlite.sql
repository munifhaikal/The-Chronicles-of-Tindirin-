-- Chronicles of Tindirin (Twenty Questions) — Embedded SQLite Schema
-- Case-insensitive uniqueness uses COLLATE NOCASE; in_game_id immutability is enforced via trigger.

CREATE TABLE IF NOT EXISTS users (
    user_id        TEXT PRIMARY KEY,
    in_game_id     TEXT NOT NULL UNIQUE COLLATE NOCASE,
    username       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email_hash     TEXT NOT NULL UNIQUE,
    email_enc      TEXT NOT NULL,
    password_hash  TEXT NOT NULL,
    gold           INTEGER NOT NULL DEFAULT 100,
    equipped_armor TEXT NOT NULL DEFAULT 'iron_plate',
    equipped_sword TEXT NOT NULL DEFAULT 'steel_broadsword',
    equipped_pet   TEXT NOT NULL DEFAULT 'none',
    created_at     TEXT NOT NULL,
    updated_at     TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS trg_users_in_game_id_immutable
BEFORE UPDATE OF in_game_id ON users
WHEN OLD.in_game_id <> NEW.in_game_id
BEGIN
    SELECT RAISE(ABORT, 'in_game_id cannot be changed');
END;

CREATE TABLE IF NOT EXISTS user_inventory (
    user_id     TEXT NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    item_id     TEXT NOT NULL,
    category    TEXT NOT NULL,
    quantity    INTEGER NOT NULL DEFAULT 1,
    acquired_at TEXT NOT NULL,
    PRIMARY KEY (user_id, item_id)
);

CREATE INDEX IF NOT EXISTS idx_user_inventory_user ON user_inventory (user_id);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    email_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    revoked    INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_sessions_email_hash ON sessions (email_hash);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);

CREATE TABLE IF NOT EXISTS password_resets (
    reset_session_id TEXT PRIMARY KEY,
    code_hash        TEXT NOT NULL,
    email_hash       TEXT NOT NULL,
    email_enc        TEXT NOT NULL,
    created_at       REAL NOT NULL,
    expires_at       REAL NOT NULL,
    attempts         INTEGER NOT NULL DEFAULT 0,
    verified         INTEGER NOT NULL DEFAULT 0,
    used             INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_resets_email_hash ON password_resets (email_hash);

CREATE TABLE IF NOT EXISTS auth_limits (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    email_hash   TEXT NOT NULL,
    kind         TEXT NOT NULL,
    attempted_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_auth_limits_lookup
    ON auth_limits (email_hash, kind, attempted_at);

CREATE TABLE IF NOT EXISTS games (
    game_id           TEXT PRIMARY KEY,
    user_id           TEXT NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    secret_id         TEXT NOT NULL,
    category          TEXT NOT NULL,
    biome             TEXT NOT NULL DEFAULT 'dungeon',
    category_revealed INTEGER NOT NULL DEFAULT 0,
    history           TEXT NOT NULL DEFAULT '[]',
    used              INTEGER NOT NULL DEFAULT 0,
    max_questions     INTEGER NOT NULL DEFAULT 20,
    hinted            INTEGER NOT NULL DEFAULT 0,
    status            TEXT NOT NULL DEFAULT 'playing',
    score             INTEGER NOT NULL DEFAULT 0,
    gold_earned       INTEGER NOT NULL DEFAULT 0,
    active_buffs      TEXT NOT NULL DEFAULT '{}',
    difficulty        TEXT NOT NULL DEFAULT 'easy',
    enemy             TEXT NOT NULL DEFAULT 'skeleton',
    last_closeness    INTEGER NOT NULL DEFAULT 0,
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL,
    finished_at       TEXT
);

CREATE INDEX IF NOT EXISTS idx_games_user_updated ON games (user_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_games_user_status ON games (user_id, status);
CREATE INDEX IF NOT EXISTS idx_games_status_score ON games (status, score DESC);
