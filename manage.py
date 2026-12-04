"""Database & privacy management CLI: new-key, setup-db."""

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from twenty import crypto, db


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Manage PostgreSQL setup and privacy encryption keys."
    )
    parser.add_argument(
        "command",
        choices=("new-key", "setup-db"),
        help="Action to execute.",
    )
    parser.add_argument(
        "--admin-user",
        help="Optional PostgreSQL superuser for setup-db (e.g. postgres).",
    )
    parser.add_argument(
        "--admin-password",
        help="Optional PostgreSQL superuser password for setup-db.",
    )
    args = parser.parse_args()

    if args.command == "new-key":
        print(crypto.generate_privacy_key())
        return

    if args.command == "setup-db":
        db.ensure_database(
            admin_user=args.admin_user, admin_password=args.admin_password
        )
        if db.is_sqlite():
            print(f"SQLite database and schema are ready at: {db.sqlite_db_path()}")
        else:
            print("PostgreSQL database and schema are ready.")
        return


if __name__ == "__main__":
    main()
