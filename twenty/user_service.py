"""User registration, login, profile updates, password changes, and stats."""

import re
import time
from datetime import datetime

from twenty import catalog, crypto, db, mailer, security, settings

IN_GAME_ID_RE = re.compile(r"^[A-Za-z0-9_-]{3,24}$")

AuthError = security.AuthError
MAX_LOGIN_FAILURES_PER_MIN = security.MAX_LOGIN_FAILURES_PER_MIN
MAX_RESETS_PER_DAY = security.MAX_RESETS_PER_DAY
MAX_RESET_CODE_ATTEMPTS = security.MAX_RESET_CODE_ATTEMPTS
RESET_TOKEN_EXPIRY_MINUTES = security.RESET_TOKEN_EXPIRY_MINUTES
MIN_PASSWORD_LENGTH = security.MIN_PASSWORD_LENGTH

revoke_session = security.revoke_session
cancel_password_reset = security.cancel_password_reset
verify_reset_code = security.verify_reset_code
complete_password_reset = security.complete_password_reset


def _iso_str(val) -> str:
    if isinstance(val, datetime):
        return val.isoformat()
    return val or ""


def _row_to_user(row: dict) -> dict:
    armor_id = row.get("equipped_armor") or catalog.DEFAULT_EQUIPPED["armor"]
    sword_id = row.get("equipped_sword") or catalog.DEFAULT_EQUIPPED["sword"]
    pet_id = row.get("equipped_pet") or catalog.DEFAULT_EQUIPPED["pet"]
    return {
        "user_id": row["user_id"],
        "in_game_id": row["in_game_id"],
        "username": row["username"],
        "email": crypto.decrypt_text(row["email_enc"]),
        "password_hash": row["password_hash"],
        "gold": int(row.get("gold", catalog.DEFAULT_STARTING_GOLD)),
        "equipped_armor": armor_id,
        "equipped_sword": sword_id,
        "equipped_pet": pet_id,
        "bonuses": catalog.compute_loadout_bonuses(armor_id, sword_id, pet_id),
        "created_at": _iso_str(row.get("created_at")),
        "updated_at": _iso_str(row.get("updated_at")),
    }


def safe_user(user: dict) -> dict:
    """Return user fields safe to expose in API responses and UI state."""
    armor_id = user.get("equipped_armor") or catalog.DEFAULT_EQUIPPED["armor"]
    sword_id = user.get("equipped_sword") or catalog.DEFAULT_EQUIPPED["sword"]
    pet_id = user.get("equipped_pet") or catalog.DEFAULT_EQUIPPED["pet"]
    bonuses = user.get("bonuses") or catalog.compute_loadout_bonuses(
        armor_id, sword_id, pet_id
    )
    return {
        "user_id": user["user_id"],
        "in_game_id": user["in_game_id"],
        "username": user["username"],
        "email": user["email"],
        "gold": int(user.get("gold", catalog.DEFAULT_STARTING_GOLD)),
        "equipped_armor": armor_id,
        "equipped_sword": sword_id,
        "equipped_pet": pet_id,
        "bonuses": bonuses,
        "created_at": user.get("created_at", ""),
    }


def _find_row_by_email(email: str) -> dict | None:
    ehash = crypto.blind_index(security.normalize_email(email))
    with db.connect() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE email_hash = %s",
            (ehash,),
        ).fetchone()


def get_user_by_id(user_id: str) -> dict | None:
    """Return full internal user record by user_id."""
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE user_id = %s",
            (user_id,),
        ).fetchone()
    return _row_to_user(row) if row else None


def _validate_username(username: str) -> str:
    clean = settings.clean_text(username or "")
    if not 2 <= len(clean) <= 40:
        raise AuthError("Username must be between 2 and 40 characters.", status_code=400)
    return clean


def register_user(
    in_game_id: str,
    username: str,
    email: str,
    password: str,
    confirm_password: str,
) -> dict:
    """Register a player with unique case-insensitive in_game_id, username, and encrypted email."""
    clean_id = (in_game_id or "").strip()
    if not IN_GAME_ID_RE.fullmatch(clean_id):
        raise AuthError(
            "In-Game ID must be 3 to 24 characters using letters, numbers, underscores, or hyphens.",
            status_code=400,
        )

    clean_username = _validate_username(username)
    norm_email = security.normalize_email(email)

    if not mailer.ONE_ADDRESS.fullmatch(norm_email):
        raise AuthError("Enter a valid email address.", status_code=400)
    if len(password or "") < MIN_PASSWORD_LENGTH:
        raise AuthError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.",
            status_code=400,
        )
    if password != confirm_password:
        raise AuthError("Passwords do not match.", status_code=400)

    ehash = crypto.blind_index(norm_email)
    pw_hash = security.hash_password(password)
    now_iso = db.utc_now_iso()

    try:
        with db.connect(immediate=True) as conn:
            existing_id = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(in_game_id) = LOWER(%s)",
                (clean_id,),
            ).fetchone()
            if existing_id is not None:
                raise AuthError(
                    "That In-Game ID is already taken. Choose another one.",
                    status_code=409,
                )

            existing_username = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(username) = LOWER(%s)",
                (clean_username,),
            ).fetchone()
            if existing_username is not None:
                raise AuthError(
                    "That username is already taken. Choose another one.",
                    status_code=409,
                )

            existing_email = conn.execute(
                "SELECT 1 FROM users WHERE email_hash = %s",
                (ehash,),
            ).fetchone()
            if existing_email is not None:
                raise AuthError(
                    "An account with this email already exists.",
                    status_code=409,
                )

            id_rows = conn.execute(
                "SELECT user_id FROM users WHERE user_id LIKE 'USR-%'"
            ).fetchall()
            max_num = max(
                (
                    int(m.group(1))
                    for r in id_rows
                    if (m := re.search(r"(\d+)$", r["user_id"]))
                ),
                default=0,
            )
            next_id = f"USR-{max_num + 1:03d}"

            inserted = conn.execute(
                """
                INSERT INTO users
                    (user_id, in_game_id, username, email_hash, email_enc, password_hash, gold, equipped_armor, equipped_sword, equipped_pet, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    next_id,
                    clean_id,
                    clean_username,
                    ehash,
                    crypto.encrypt_text(norm_email),
                    pw_hash,
                    catalog.DEFAULT_STARTING_GOLD,
                    catalog.DEFAULT_EQUIPPED["armor"],
                    catalog.DEFAULT_EQUIPPED["sword"],
                    catalog.DEFAULT_EQUIPPED["pet"],
                    now_iso,
                    now_iso,
                ),
            ).fetchone()
    except db.UniqueConstraintError as err:
        msg = str(err).lower()
        if "in_game_id" in msg:
            raise AuthError(
                "That In-Game ID is already taken. Choose another one.",
                status_code=409,
            ) from None
        if "username" in msg:
            raise AuthError(
                "That username is already taken. Choose another one.",
                status_code=409,
            ) from None
        raise AuthError(
            "An account with this email, username, or In-Game ID already exists.",
            status_code=409,
        ) from None

    return safe_user(_row_to_user(inserted))


def login_user(email: str, password: str) -> tuple[str, dict]:
    """Authenticate credentials with 5-attempts/minute rate limiting and issue a session token."""
    norm_email = security.normalize_email(email)
    if not mailer.ONE_ADDRESS.fullmatch(norm_email) or not password:
        raise AuthError("Invalid email or password.", status_code=401)

    now = time.time()
    recent_failures = security.check_login_rate_limit(norm_email, now=now)

    row = _find_row_by_email(norm_email)
    user = _row_to_user(row) if row else None
    pw_hash = user["password_hash"] if user else security.DUMMY_HASH
    ok = security.verify_password(password, pw_hash) and user is not None

    if not ok:
        security.record_login_failure(recent_failures, norm_email, now=now)

    security.clear_login_failures(norm_email)
    raw_session = security.create_session(user)
    return raw_session, safe_user(user)


def validate_session(raw_token: str | None) -> dict | None:
    """Return safe user details when raw_token maps to an active session."""
    row = security.lookup_session_user_row(raw_token)
    if not row:
        return None
    return safe_user(_row_to_user(row))


def update_username(user_id: str, new_username: str) -> dict:
    """Update display username (unique case-insensitively) and return updated safe_user."""
    clean_username = _validate_username(new_username)
    try:
        with db.connect(immediate=True) as conn:
            dup = conn.execute(
                "SELECT 1 FROM users WHERE LOWER(username) = LOWER(%s) AND user_id != %s",
                (clean_username, user_id),
            ).fetchone()
            if dup is not None:
                raise AuthError(
                    "That username is already taken. Choose another one.",
                    status_code=409,
                )
            row = conn.execute(
                """
                UPDATE users
                SET username = %s, updated_at = %s
                WHERE user_id = %s
                RETURNING *
                """,
                (clean_username, db.utc_now_iso(), user_id),
            ).fetchone()
    except db.UniqueConstraintError:
        raise AuthError(
            "That username is already taken. Choose another one.",
            status_code=409,
        ) from None
    if not row:
        raise AuthError("Account not found.", status_code=404)
    return safe_user(_row_to_user(row))


def change_password(
    user_id: str,
    current_password: str,
    new_password: str,
    confirm_password: str,
    current_raw_token: str | None = None,
) -> None:
    """Verify current password, update bcrypt hash, and revoke other active sessions."""
    if len(new_password or "") < MIN_PASSWORD_LENGTH:
        raise AuthError(
            f"New password must be at least {MIN_PASSWORD_LENGTH} characters long.",
            status_code=400,
        )
    if new_password != confirm_password:
        raise AuthError("New passwords do not match.", status_code=400)

    with db.connect(immediate=True) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE user_id = %s",
            (user_id,),
        ).fetchone()
        if not row:
            raise AuthError("Account not found.", status_code=404)
        if not security.verify_password(current_password or "", row["password_hash"]):
            raise AuthError("Current password is incorrect.", status_code=401)
        if current_password == new_password:
            raise AuthError(
                "New password must be different from your current password.",
                status_code=400,
            )

        conn.execute(
            "UPDATE users SET password_hash = %s, updated_at = %s WHERE user_id = %s",
            (security.hash_password(new_password), db.utc_now_iso(), user_id),
        )

    security.revoke_other_user_sessions(user_id, current_raw_token)


def request_password_reset(email: str) -> dict:
    """Start a session-bound 6-digit password reset flow."""
    norm_email = security.normalize_email(email)
    row = _find_row_by_email(norm_email)
    user = _row_to_user(row) if row else None
    return security.request_password_reset(norm_email, user)


def get_user_stats(user_id: str) -> dict:
    """Return game statistics and global leaderboard rank for user_id."""
    with db.connect() as conn:
        counts = conn.execute(
            """
            SELECT
                COUNT(*) FILTER (WHERE status IN ('won', 'lost')) AS games_played,
                COUNT(*) FILTER (WHERE status = 'won') AS wins,
                COUNT(*) FILTER (WHERE status = 'lost') AS losses,
                COUNT(*) FILTER (WHERE status = 'playing') AS active_games,
                MIN(used) FILTER (WHERE status = 'won') AS best_turns,
                COALESCE(SUM(score) FILTER (WHERE status IN ('won', 'lost')), 0) AS total_score
            FROM games
            WHERE user_id = %s
            """,
            (user_id,),
        ).fetchone()

        rank_row = conn.execute(
            """
            WITH ranked AS (
                SELECT
                    u.user_id,
                    ROW_NUMBER() OVER (
                        ORDER BY
                            COALESCE(SUM(g.score) FILTER (WHERE g.status IN ('won', 'lost')), 0) DESC,
                            COUNT(g.game_id) FILTER (WHERE g.status = 'won') DESC,
                            MIN(g.used) FILTER (WHERE g.status = 'won') ASC NULLS LAST,
                            u.in_game_id ASC
                    ) AS rank
                FROM users u
                LEFT JOIN games g ON g.user_id = u.user_id
                GROUP BY u.user_id, u.in_game_id
            )
            SELECT rank FROM ranked WHERE user_id = %s
            """,
            (user_id,),
        ).fetchone()

    games_played = int(counts["games_played"] or 0)
    wins = int(counts["wins"] or 0)
    win_rate = round((wins / games_played) * 100, 1) if games_played > 0 else 0.0
    return {
        "games_played": games_played,
        "wins": wins,
        "losses": int(counts["losses"] or 0),
        "active_games": int(counts["active_games"] or 0),
        "win_rate": win_rate,
        "best_turns": int(counts["best_turns"]) if counts["best_turns"] is not None else None,
        "total_score": int(counts["total_score"] or 0),
        "rank": int(rank_row["rank"]) if rank_row else None,
    }
