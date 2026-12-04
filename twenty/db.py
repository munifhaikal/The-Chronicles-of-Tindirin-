"""Dual-backend database helper: embedded SQLite by default, PostgreSQL via DATABASE_URL."""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

try:
    import psycopg
    from psycopg import errors as pg_errors
    from psycopg import sql
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover - optional when running SQLite-only builds
    psycopg = None  # type: ignore[assignment]
    pg_errors = None  # type: ignore[assignment]
    sql = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]

from twenty import settings

PG_SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
SQLITE_SCHEMA_PATH = Path(__file__).resolve().parent / "schema_sqlite.sql"
ACTIVE_SCHEMA = os.environ.get("DB_SCHEMA", "public").strip() or "public"


class UniqueConstraintError(Exception):
    """Raised on duplicate unique key across SQLite or PostgreSQL."""


class ImmutableFieldError(Exception):
    """Raised when an immutable column (such as users.in_game_id) is modified."""


def utc_now_iso() -> str:
    """Return current UTC timestamp formatted consistently as ISO-8601."""
    return datetime.now(timezone.utc).isoformat()


def backend_name() -> str:
    """Select 'postgres' when DATABASE_URL or DB_BACKEND=postgres is set; otherwise 'sqlite'."""
    db_url = settings.optional_setting("DATABASE_URL")
    if db_url.lower().startswith(("postgresql://", "postgres://")):
        return "postgres"
    if settings.optional_setting("DB_BACKEND").lower() in ("postgres", "postgresql"):
        return "postgres"
    return "sqlite"


def is_sqlite() -> bool:
    """Return True when the active database backend is embedded SQLite."""
    return backend_name() == "sqlite"


def sqlite_db_path() -> Path:
    """Return path to the embedded SQLite database file."""
    db_url = settings.optional_setting("DATABASE_URL")
    if db_url.lower().startswith("sqlite:///"):
        raw_path = db_url[len("sqlite:///") :]
        path = Path(raw_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
    return settings.get_data_dir() / "twenty_questions.db"


def _db_settings() -> dict[str, Any]:
    db_url = settings.optional_setting("DATABASE_URL")
    if db_url.lower().startswith(("postgresql://", "postgres://")):
        return {"dsn": db_url}
    host = settings.optional_setting("DB_HOST", "127.0.0.1")
    port = settings.optional_setting("DB_PORT", "5432")
    dbname = settings.optional_setting("DB_NAME")
    user = settings.optional_setting("DB_USER")
    password = settings.optional_setting("DB_PASSWORD")
    missing = [
        k
        for k, v in (
            ("DB_HOST", host),
            ("DB_PORT", port),
            ("DB_NAME", dbname),
            ("DB_USER", user),
            ("DB_PASSWORD", password),
        )
        if not v
    ]
    if missing:
        raise RuntimeError(
            f"Set {', '.join(missing)} (or DATABASE_URL) to connect to PostgreSQL."
        )
    return {
        "host": host,
        "port": int(port),
        "dbname": dbname,
        "user": user,
        "password": password,
    }


def _translate_sql_for_sqlite(query: str) -> str:
    translated = re.sub(r"::jsonb\b", "", query)
    translated = re.sub(r"\bFOR\s+UPDATE\b", "", translated, flags=re.IGNORECASE)
    translated = re.sub(
        r"\bNOW\(\)",
        "STRFTIME('%Y-%m-%dT%H:%M:%f+00:00', 'now')",
        translated,
        flags=re.IGNORECASE,
    )
    translated = translated.replace("%s", "?")
    return translated


class _SQLiteCursor:
    def __init__(self, cur: sqlite3.Cursor):
        self._cur = cur

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    def fetchone(self) -> dict | None:
        row = self._cur.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self) -> list[dict]:
        return [dict(row) for row in self._cur.fetchall()]


class _SQLiteConn:
    def __init__(self, raw: sqlite3.Connection):
        self._raw = raw

    def execute(self, query: str, params: tuple | list = ()) -> _SQLiteCursor:
        sql_text = _translate_sql_for_sqlite(query)
        try:
            cur = self._raw.execute(sql_text, params)
        except sqlite3.IntegrityError as err:
            msg = str(err).lower()
            if "cannot be changed" in msg:
                raise ImmutableFieldError(str(err)) from err
            if "unique" in msg:
                raise UniqueConstraintError(str(err)) from err
            raise
        return _SQLiteCursor(cur)

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()


class _PGConn:
    def __init__(self, raw: psycopg.Connection):
        self._raw = raw

    def execute(self, query: Any, params: tuple | list | None = None):
        try:
            return self._raw.execute(query, params) if params is not None else self._raw.execute(query)
        except pg_errors.UniqueViolation as err:
            raise UniqueConstraintError(str(err)) from err
        except pg_errors.RaiseException as err:
            if "cannot be changed" in str(err).lower():
                raise ImmutableFieldError(str(err)) from err
            raise

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()


@contextmanager
def connect(autocommit: bool = False, immediate: bool = False) -> Iterator[_SQLiteConn | _PGConn]:
    """Open a SQLite or PostgreSQL connection with dict rows and transaction handling."""
    if is_sqlite():
        raw = sqlite3.connect(
            sqlite_db_path(),
            isolation_level=None,
            timeout=30.0,
            check_same_thread=False,
        )
        raw.row_factory = sqlite3.Row
        raw.execute("PRAGMA foreign_keys = ON")
        raw.execute("PRAGMA busy_timeout = 5000")
        raw.execute("PRAGMA journal_mode = WAL")
        wrapper = _SQLiteConn(raw)
        try:
            if not autocommit:
                raw.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            yield wrapper
            if not autocommit and raw.in_transaction:
                raw.commit()
        except Exception:
            if not autocommit and raw.in_transaction:
                raw.rollback()
            raise
        finally:
            raw.close()
        return

    if psycopg is None:
        raise RuntimeError(
            "PostgreSQL backend selected, but 'psycopg' is not installed. Use SQLite or install psycopg[binary]."
        )
    cfg = _db_settings()
    if "dsn" in cfg:
        raw_pg = psycopg.connect(cfg["dsn"], autocommit=autocommit, row_factory=dict_row)
    else:
        raw_pg = psycopg.connect(
            host=cfg["host"],
            port=cfg["port"],
            dbname=cfg["dbname"],
            user=cfg["user"],
            password=cfg["password"],
            autocommit=autocommit,
            row_factory=dict_row,
        )
    pg_wrapper = _PGConn(raw_pg)
    try:
        if ACTIVE_SCHEMA and ACTIVE_SCHEMA != "public":
            raw_pg.execute(
                sql.SQL("SET search_path TO {}, public").format(
                    sql.Identifier(ACTIVE_SCHEMA)
                )
            )
        yield pg_wrapper
        if not autocommit:
            raw_pg.commit()
    except Exception:
        if not autocommit:
            raw_pg.rollback()
        raise
    finally:
        raw_pg.close()


def _sqlite_column_names(raw: sqlite3.Connection, table: str) -> set[str]:
    rows = raw.execute(f"PRAGMA table_info({table})").fetchall()
    return {row["name"] for row in rows}


def _apply_sqlite_migrations(raw: sqlite3.Connection) -> None:
    user_cols = _sqlite_column_names(raw, "users")
    for col, col_def in (
        ("gold", "INTEGER NOT NULL DEFAULT 100"),
        ("equipped_armor", "TEXT NOT NULL DEFAULT 'iron_plate'"),
        ("equipped_sword", "TEXT NOT NULL DEFAULT 'steel_broadsword'"),
        ("equipped_pet", "TEXT NOT NULL DEFAULT 'none'"),
    ):
        if col not in user_cols:
            raw.execute(f"ALTER TABLE users ADD COLUMN {col} {col_def}")

    game_cols = _sqlite_column_names(raw, "games")
    for col, col_def in (
        ("biome", "TEXT NOT NULL DEFAULT 'dungeon'"),
        ("category_revealed", "INTEGER NOT NULL DEFAULT 0"),
        ("max_questions", "INTEGER NOT NULL DEFAULT 20"),
        ("gold_earned", "INTEGER NOT NULL DEFAULT 0"),
        ("active_buffs", "TEXT NOT NULL DEFAULT '{}'"),
        ("last_closeness", "INTEGER NOT NULL DEFAULT 0"),
        ("difficulty", "TEXT NOT NULL DEFAULT 'easy'"),
        ("enemy", "TEXT NOT NULL DEFAULT 'skeleton'"),
    ):
        if col not in game_cols:
            raw.execute(f"ALTER TABLE games ADD COLUMN {col} {col_def}")


def apply_schema() -> None:
    """Create all tables, triggers, and indexes for the active database backend."""
    if is_sqlite():
        ddl = SQLITE_SCHEMA_PATH.read_text(encoding="utf-8")
        raw = sqlite3.connect(
            sqlite_db_path(),
            isolation_level=None,
            timeout=30.0,
            check_same_thread=False,
        )
        raw.row_factory = sqlite3.Row
        try:
            raw.execute("PRAGMA foreign_keys = ON")
            raw.execute("PRAGMA journal_mode = WAL")
            raw.executescript(ddl)
            _apply_sqlite_migrations(raw)
        finally:
            raw.close()
        return

    ddl = PG_SCHEMA_PATH.read_text(encoding="utf-8")
    with connect(autocommit=True) as conn:
        if ACTIVE_SCHEMA and ACTIVE_SCHEMA != "public":
            conn.execute(
                sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(
                    sql.Identifier(ACTIVE_SCHEMA)
                )
            )
            conn.execute(
                sql.SQL("SET search_path TO {}, public").format(
                    sql.Identifier(ACTIVE_SCHEMA)
                )
            )
        conn.execute(ddl)


def ensure_database(
    admin_user: str | None = None, admin_password: str | None = None
) -> None:
    """Ensure SQLite schema exists or provision PostgreSQL DB_USER/DB_NAME and schema."""
    if is_sqlite():
        apply_schema()
        return

    if psycopg is None:
        raise RuntimeError(
            "PostgreSQL backend selected, but 'psycopg' is not installed. Use SQLite or install psycopg[binary]."
        )
    cfg = _db_settings()
    if "dsn" in cfg:
        apply_schema()
        return

    su_user = (admin_user or cfg["user"]).strip()
    su_pw = cfg["password"] if admin_password is None else admin_password

    with psycopg.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname="postgres",
        user=su_user,
        password=su_pw,
        autocommit=True,
        row_factory=dict_row,
    ) as admin_conn:
        app_user = cfg["user"]
        app_db = cfg["dbname"]

        if app_user != "postgres":
            role_exists = admin_conn.execute(
                "SELECT 1 FROM pg_roles WHERE rolname = %s", (app_user,)
            ).fetchone()
            if not role_exists:
                admin_conn.execute(
                    sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD {}").format(
                        sql.Identifier(app_user), sql.Literal(cfg["password"])
                    )
                )

        db_exists = admin_conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (app_db,)
        ).fetchone()
        if not db_exists:
            admin_conn.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(app_db), sql.Identifier(app_user)
                )
            )

    apply_schema()
