"""Standalone CLI script to initialize and verify the Chronicles of Tindirin user database."""

import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

REQUIRED_TABLES = (
    "users",
    "sessions",
    "password_resets",
    "games",
    "user_inventory",
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize the user database and schema for Chronicles of Tindirin."
    )
    parser.add_argument(
        "--data-dir",
        help="Override player data directory (sets TWENTY_DATA_DIR for SQLite/settings.json).",
    )
    parser.add_argument(
        "--postgres",
        action="store_true",
        help="Force PostgreSQL mode instead of embedded SQLite default.",
    )
    parser.add_argument(
        "--admin-user",
        help="Optional PostgreSQL superuser for initial DB/role provisioning.",
    )
    parser.add_argument(
        "--admin-password",
        help="Optional PostgreSQL superuser password.",
    )
    args = parser.parse_args()

    if args.data_dir:
        os.environ["TWENTY_DATA_DIR"] = str(Path(args.data_dir).expanduser().resolve())
    if args.postgres:
        os.environ["DB_BACKEND"] = "postgres"

    from twenty import crypto, db, settings

    crypto.ensure_privacy_key()
    db.ensure_database(admin_user=args.admin_user, admin_password=args.admin_password)

    with db.connect() as conn:
        if db.is_sqlite():
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            present = {row["name"] for row in rows}
        else:
            rows = conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = CURRENT_SCHEMA()"
            ).fetchall()
            present = {row["table_name"] for row in rows}

    missing = [t for t in REQUIRED_TABLES if t not in present]
    if missing:
        raise RuntimeError(f"Database initialization incomplete; missing tables: {missing}")

    backend = db.backend_name()
    print(f"Database backend : {backend}")
    if db.is_sqlite():
        print(f"SQLite file      : {db.sqlite_db_path()}")
    print(f"Settings file    : {settings.settings_file_path()}")
    print(f"Verified tables  : {', '.join(REQUIRED_TABLES)}")
    print("Done! Run `python launcher.py` (or `python -m twenty.api`) to start the game.")


if __name__ == "__main__":
    main()
