-- Chronicles of Tindirin (Twenty Questions) — PostgreSQL Schema
-- Email columns store Fernet-encrypted ciphertext (PRIVACY_KEY) plus keyed HMAC-SHA256 blind indexes.

CREATE TABLE IF NOT EXISTS users (
    user_id        TEXT PRIMARY KEY,
    in_game_id     TEXT NOT NULL UNIQUE,
    username       TEXT NOT NULL,
    email_hash     TEXT NOT NULL UNIQUE,
    email_enc      TEXT NOT NULL,
    password_hash  TEXT NOT NULL,
    gold           INTEGER NOT NULL DEFAULT 100,
    equipped_armor TEXT NOT NULL DEFAULT 'iron_plate',
    equipped_sword TEXT NOT NULL DEFAULT 'steel_broadsword',
    equipped_pet   TEXT NOT NULL DEFAULT 'none',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE users ADD COLUMN IF NOT EXISTS gold INTEGER NOT NULL DEFAULT 100;
ALTER TABLE users ADD COLUMN IF NOT EXISTS equipped_armor TEXT NOT NULL DEFAULT 'iron_plate';
ALTER TABLE users ADD COLUMN IF NOT EXISTS equipped_sword TEXT NOT NULL DEFAULT 'steel_broadsword';
ALTER TABLE users ADD COLUMN IF NOT EXISTS equipped_pet TEXT NOT NULL DEFAULT 'none';

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_in_game_id_lower
    ON users (LOWER(in_game_id));

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_lower
    ON users (LOWER(username));

CREATE OR REPLACE FUNCTION prevent_in_game_id_change()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.in_game_id IS DISTINCT FROM OLD.in_game_id THEN
        RAISE EXCEPTION 'in_game_id cannot be changed';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_users_in_game_id_immutable ON users;
CREATE TRIGGER trg_users_in_game_id_immutable
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION prevent_in_game_id_change();

CREATE TABLE IF NOT EXISTS user_inventory (
    user_id     TEXT NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    item_id     TEXT NOT NULL,
    category    TEXT NOT NULL,
    quantity    INTEGER NOT NULL DEFAULT 1,
    acquired_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, item_id)
);

CREATE INDEX IF NOT EXISTS idx_user_inventory_user ON user_inventory (user_id);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    email_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked    BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_sessions_email_hash ON sessions (email_hash);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);

CREATE TABLE IF NOT EXISTS password_resets (
    reset_session_id TEXT PRIMARY KEY,
    code_hash        TEXT NOT NULL,
    email_hash       TEXT NOT NULL,
    email_enc        TEXT NOT NULL,
    created_at       DOUBLE PRECISION NOT NULL,
    expires_at       DOUBLE PRECISION NOT NULL,
    attempts         INTEGER NOT NULL DEFAULT 0,
    verified         BOOLEAN NOT NULL DEFAULT FALSE,
    used             BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_resets_email_hash ON password_resets (email_hash);

CREATE TABLE IF NOT EXISTS auth_limits (
    id           BIGSERIAL PRIMARY KEY,
    email_hash   TEXT NOT NULL,
    kind         TEXT NOT NULL,
    attempted_at DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_auth_limits_lookup
    ON auth_limits (email_hash, kind, attempted_at);

CREATE TABLE IF NOT EXISTS games (
    game_id           TEXT PRIMARY KEY,
    user_id           TEXT NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    secret_id         TEXT NOT NULL,
    category          TEXT NOT NULL,
    biome             TEXT NOT NULL DEFAULT 'dungeon',
    category_revealed BOOLEAN NOT NULL DEFAULT FALSE,
    history           JSONB NOT NULL DEFAULT '[]'::jsonb,
    used              INTEGER NOT NULL DEFAULT 0,
    max_questions     INTEGER NOT NULL DEFAULT 20,
    hinted            BOOLEAN NOT NULL DEFAULT FALSE,
    status            TEXT NOT NULL DEFAULT 'playing',
    score             INTEGER NOT NULL DEFAULT 0,
    gold_earned       INTEGER NOT NULL DEFAULT 0,
    active_buffs      JSONB NOT NULL DEFAULT '{}'::jsonb,
    difficulty        TEXT NOT NULL DEFAULT 'easy',
    enemy             TEXT NOT NULL DEFAULT 'skeleton',
    last_closeness    INTEGER NOT NULL DEFAULT 0,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at       TIMESTAMPTZ
);

ALTER TABLE games ADD COLUMN IF NOT EXISTS biome TEXT NOT NULL DEFAULT 'dungeon';
ALTER TABLE games ADD COLUMN IF NOT EXISTS category_revealed BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE games ADD COLUMN IF NOT EXISTS max_questions INTEGER NOT NULL DEFAULT 20;
ALTER TABLE games ADD COLUMN IF NOT EXISTS gold_earned INTEGER NOT NULL DEFAULT 0;
ALTER TABLE games ADD COLUMN IF NOT EXISTS active_buffs JSONB NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE games ADD COLUMN IF NOT EXISTS last_closeness INTEGER NOT NULL DEFAULT 0;
ALTER TABLE games ADD COLUMN IF NOT EXISTS difficulty TEXT NOT NULL DEFAULT 'easy';
ALTER TABLE games ADD COLUMN IF NOT EXISTS enemy TEXT NOT NULL DEFAULT 'skeleton';

CREATE INDEX IF NOT EXISTS idx_games_user_updated ON games (user_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_games_user_status ON games (user_id, status);
CREATE INDEX IF NOT EXISTS idx_games_status_score ON games (status, score DESC);
