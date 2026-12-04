"""Game state stores, per-game non-blocking concurrency locks, and RPG turn resolution."""

import json
import secrets as py_secrets
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from langgraph.checkpoint.memory import InMemorySaver

from twenty import catalog, db, rules
from twenty.graph import build_graph, generate_hint_text


class GameBusyError(Exception):
    """Raised when a move is attempted on a game_id that already has a turn in flight."""


class _GameLockRegistry:
    """Thread-safe non-blocking per-game_id mutex registry."""

    def __init__(self):
        self._guard = threading.Lock()
        self._locks: dict[str, threading.Lock] = {}

    @contextmanager
    def acquire(self, game_id: str) -> Iterator[None]:
        with self._guard:
            lock = self._locks.setdefault(game_id, threading.Lock())
        acquired = lock.acquire(blocking=False)
        if not acquired:
            raise GameBusyError(
                "A move is already in progress for this quest. Wait a moment and try again."
            )
        try:
            yield
        finally:
            lock.release()


def _iso_str(val) -> str | None:
    if isinstance(val, datetime):
        return val.isoformat()
    return val


def _parse_json(value, default):
    if value is None:
        return default
    if isinstance(value, (list, dict)):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, type(default)) else default
        except json.JSONDecodeError:
            return default
    return default


def _last_closeness(history: list[dict] | None) -> int | None:
    if not history:
        return None
    for entry in reversed(history):
        if entry.get("who") == "host" and entry.get("closeness") is not None:
            try:
                return max(0, min(100, int(entry["closeness"])))
            except (TypeError, ValueError):
                return None
    return None


def calculate_score(
    status: str, used: int, hinted: bool, difficulty: str = "easy"
) -> int:
    if status != "won":
        return 0
    cfg = rules.get_difficulty(difficulty)
    base = 100 + max(0, cfg["max_questions"] - used) * 10 - (15 if hinted else 0)
    return int(round(max(50, base) * cfg["multiplier"]))


class Store:
    """In-memory game store used by CLI mode (`play.py`) and offline engine unit tests."""

    def __init__(self):
        self.graph = build_graph(InMemorySaver())
        self.secrets: dict[str, str] = {}
        self.locks: dict[str, threading.Lock] = {}
        self.latest_id: str | None = None

    def create(self, secret_id: str | None = None):
        game_id = uuid.uuid4().hex
        self.secrets[game_id] = secret_id or rules.pick_secret()
        self.locks[game_id] = threading.Lock()
        self.latest_id = game_id
        return game_id

    def _require(self, game_id: str) -> None:
        if game_id not in self.secrets:
            raise KeyError(game_id)

    def state(self, game_id: str):
        self._require(game_id)
        return self.graph.get_state({"configurable": {"thread_id": game_id}}).values

    def check(self, game_id: str, turn: dict):
        values = self.state(game_id)
        if values.get("status") in ("won", "lost"):
            raise rules.BadMove("Game Over. Start a new one.")
        if turn["action"] == "hint":
            if values.get("hinted"):
                raise rules.BadMove("You have already used your hint.")
            if values.get("used", 0) < rules.HINT_AFTER:
                raise rules.BadMove(
                    f"A hint unlocks after {rules.HINT_AFTER} questions."
                )

    def play(self, game_id: str, turn: dict):
        self._require(game_id)
        with self.locks[game_id]:
            self.check(game_id, turn)
            self.graph.invoke(
                {"turn": turn, "secret_id": self.secrets[game_id]},
                {"configurable": {"thread_id": game_id}},
            )
            return self.view(game_id)

    def view(self, game_id: str):
        values = self.state(game_id)
        secret = rules.BY_ID[self.secrets[game_id]]
        status = values.get("status", "playing")
        used = values.get("used", 0)
        history = values.get("history", [])
        return {
            "id": game_id,
            "category": secret["category"],
            "history": history,
            "used": used,
            "max": rules.MAX_QUESTIONS,
            "status": status,
            "hint_ready": status == "playing"
            and used >= rules.HINT_AFTER
            and not values.get("hinted"),
            "last_closeness": _last_closeness(history),
            "answer": secret["name"] if status != "playing" else None,
        }


class PostgresStore:
    """Database-backed game store supporting embedded SQLite (default) and PostgreSQL."""

    def __init__(self):
        self.graph = build_graph(checkpointer=None)
        self._game_locks = _GameLockRegistry()

    def _pick_secret_for_user(self, conn, user_id: str) -> str:
        last = conn.execute(
            "SELECT secret_id FROM games WHERE user_id = %s ORDER BY created_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        if not last or len(rules.SECRETS) <= 1:
            return rules.pick_secret()
        candidates = [s["id"] for s in rules.SECRETS if s["id"] != last["secret_id"]]
        return py_secrets.choice(candidates)

    def _user_bonuses(self, conn, user_id: str) -> dict:
        row = conn.execute(
            "SELECT equipped_armor, equipped_sword, equipped_pet FROM users WHERE user_id = %s",
            (user_id,),
        ).fetchone()
        if not row:
            return catalog.compute_loadout_bonuses(None, None, None)
        return catalog.compute_loadout_bonuses(
            row.get("equipped_armor"),
            row.get("equipped_sword"),
            row.get("equipped_pet"),
        )

    def view_from_row(self, row: dict, bonuses: dict | None = None) -> dict:
        secret = rules.BY_ID[row["secret_id"]]
        cfg = rules.get_difficulty(row.get("difficulty"))
        status = row.get("status", "playing")
        used = int(row.get("used", 0))
        hinted = bool(row.get("hinted", False))
        revealed = bool(row.get("category_revealed", False)) or hinted or status != "playing"
        hint_reduction = int((bonuses or {}).get("hint_reduction", 0))
        hint_after = max(1, cfg["hint_after"] - hint_reduction)
        max_questions = int(row.get("max_questions") or cfg["max_questions"])
        enemy_key = row.get("enemy") or cfg["enemy"]
        history = _parse_json(row.get("history"), [])
        active_buffs = _parse_json(row.get("active_buffs"), {})
        return {
            "id": row["game_id"],
            "biome": row.get("biome") or "dungeon",
            "category": row["category"] if revealed else "Unknown",
            "category_revealed": revealed,
            "difficulty": cfg["id"],
            "enemy": enemy_key,
            "enemy_name": rules.enemy_display_name(enemy_key, cfg["id"]),
            "history": list(history),
            "used": used,
            "max": max_questions,
            "hint_after": hint_after,
            "status": status,
            "hinted": hinted,
            "hint_ready": status == "playing" and used >= hint_after and not hinted,
            "score": int(row.get("score", 0)),
            "gold_earned": int(row.get("gold_earned", 0)),
            "active_buffs": active_buffs,
            "last_closeness": _last_closeness(history),
            "answer": secret["name"] if status != "playing" else None,
            "created_at": _iso_str(row.get("created_at")),
            "updated_at": _iso_str(row.get("updated_at")),
            "finished_at": _iso_str(row.get("finished_at")),
        }

    def summary_from_row(self, row: dict) -> dict:
        secret = rules.BY_ID[row["secret_id"]]
        cfg = rules.get_difficulty(row.get("difficulty"))
        status = row.get("status", "playing")
        hinted = bool(row.get("hinted", False))
        revealed = bool(row.get("category_revealed", False)) or hinted or status != "playing"
        max_questions = int(row.get("max_questions") or cfg["max_questions"])
        enemy_key = row.get("enemy") or cfg["enemy"]
        return {
            "id": row["game_id"],
            "biome": row.get("biome") or "dungeon",
            "category": row["category"] if revealed else "Unknown",
            "category_revealed": revealed,
            "difficulty": cfg["id"],
            "enemy": enemy_key,
            "enemy_name": rules.enemy_display_name(enemy_key, cfg["id"]),
            "used": int(row.get("used", 0)),
            "max": max_questions,
            "status": status,
            "score": int(row.get("score", 0)),
            "gold_earned": int(row.get("gold_earned", 0)),
            "answer": secret["name"] if status != "playing" else None,
            "created_at": _iso_str(row.get("created_at")),
            "updated_at": _iso_str(row.get("updated_at")),
        }

    def create(
        self,
        user_id: str,
        secret_id: str | None = None,
        difficulty: str = "easy",
        biome: str = "dungeon",
    ) -> dict:
        cfg = rules.get_difficulty(difficulty)
        try:
            biome_key = catalog.validate_biome(biome)
        except ValueError as err:
            raise rules.BadMove(str(err)) from None

        game_id = uuid.uuid4().hex
        now_iso = db.utc_now_iso()
        boss = catalog.get_biome_boss(biome_key, cfg["id"])
        with db.connect(immediate=True) as conn:
            bonuses = self._user_bonuses(conn, user_id)
            max_questions = cfg["max_questions"] + int(bonuses["extra_turns"])
            chosen_id = secret_id or self._pick_secret_for_user(conn, user_id)
            category = rules.BY_ID[chosen_id]["category"]
            row = conn.execute(
                """
                INSERT INTO games (
                    game_id, user_id, secret_id, category, biome, category_revealed,
                    history, used, max_questions, hinted, status, score, gold_earned,
                    active_buffs, difficulty, enemy, created_at, updated_at
                )
                VALUES (%s, %s, %s, %s, %s, FALSE, '[]', 0, %s, FALSE, 'playing', 0, 0, '{}', %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    game_id,
                    user_id,
                    chosen_id,
                    category,
                    biome_key,
                    max_questions,
                    cfg["id"],
                    boss["enemy"],
                    now_iso,
                    now_iso,
                ),
            ).fetchone()
        return self.view_from_row(row, bonuses=bonuses)

    def set_difficulty(
        self,
        user_id: str,
        game_id: str,
        difficulty: str,
        biome: str = "dungeon",
    ) -> dict:
        cfg = rules.get_difficulty(difficulty)
        try:
            biome_key = catalog.validate_biome(biome)
        except ValueError as err:
            raise rules.BadMove(str(err)) from None

        with self._game_locks.acquire(game_id):
            with db.connect(immediate=True) as conn:
                row = conn.execute(
                    "SELECT * FROM games WHERE game_id = %s AND user_id = %s FOR UPDATE",
                    (game_id, user_id),
                ).fetchone()
                if not row:
                    raise KeyError(game_id)
                if row["status"] != "playing" or int(row["used"]) > 0:
                    raise rules.BadMove(
                        "Cannot change difficulty after turns have started."
                    )
                bonuses = self._user_bonuses(conn, user_id)
                active_buffs = _parse_json(row.get("active_buffs"), {})
                hourglass_bonus = (
                    catalog.HOURGLASS_EXTRA_TURNS
                    if active_buffs.get("hourglass_time")
                    else 0
                )
                max_questions = (
                    cfg["max_questions"] + int(bonuses["extra_turns"]) + hourglass_bonus
                )
                boss = catalog.get_biome_boss(biome_key, cfg["id"])
                updated = conn.execute(
                    """
                    UPDATE games
                    SET difficulty = %s, enemy = %s, biome = %s, max_questions = %s, updated_at = %s
                    WHERE game_id = %s
                    RETURNING *
                    """,
                    (
                        cfg["id"],
                        boss["enemy"],
                        biome_key,
                        max_questions,
                        db.utc_now_iso(),
                        game_id,
                    ),
                ).fetchone()
        return self.view_from_row(updated, bonuses=bonuses)

    def get_game(self, user_id: str, game_id: str) -> dict:
        with db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM games WHERE game_id = %s AND user_id = %s",
                (game_id, user_id),
            ).fetchone()
            if not row:
                raise KeyError(game_id)
            bonuses = self._user_bonuses(conn, user_id)
        return self.view_from_row(row, bonuses=bonuses)

    def latest_game(self, user_id: str) -> dict | None:
        with db.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM games
                WHERE user_id = %s
                ORDER BY (status = 'playing') DESC, updated_at DESC
                LIMIT 1
                """,
                (user_id,),
            ).fetchone()
            if not row:
                return None
            bonuses = self._user_bonuses(conn, user_id)
        return self.view_from_row(row, bonuses=bonuses)

    def list_games(self, user_id: str, limit: int = 20) -> list[dict]:
        with db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM games
                WHERE user_id = %s
                ORDER BY updated_at DESC
                LIMIT %s
                """,
                (user_id, limit),
            ).fetchall()
        return [self.summary_from_row(row) for row in rows]

    def play(self, user_id: str, game_id: str, turn: dict) -> dict:
        with self._game_locks.acquire(game_id):
            with db.connect() as conn:
                row = conn.execute(
                    "SELECT * FROM games WHERE game_id = %s AND user_id = %s",
                    (game_id, user_id),
                ).fetchone()
                if not row:
                    raise KeyError(game_id)
                bonuses = self._user_bonuses(conn, user_id)

            cfg = rules.get_difficulty(row.get("difficulty"))
            status = row["status"]
            used = int(row["used"])
            hinted = bool(row["hinted"])
            max_questions = int(row.get("max_questions") or cfg["max_questions"])
            hint_after = max(1, cfg["hint_after"] - int(bonuses["hint_reduction"]))
            history = _parse_json(row.get("history"), [])
            active_buffs = _parse_json(row.get("active_buffs"), {})

            if status in ("won", "lost"):
                raise rules.BadMove("Game Over. Start a new one.")
            if turn["action"] == "hint":
                if hinted:
                    raise rules.BadMove("You have already used your hint.")
                if used < hint_after:
                    raise rules.BadMove(
                        f"A hint unlocks after {hint_after} questions."
                    )

            # Run LLM/graph outside DB write lock while per-game lock blocks duplicates
            result = self.graph.invoke(
                {
                    "secret_id": row["secret_id"],
                    "turn": turn,
                    "history": list(history),
                    "used": used,
                    "hinted": hinted,
                    "status": status,
                    "max_questions": max_questions,
                }
            )

            new_status = result.get("status", "playing")
            new_used = int(result.get("used", used))
            new_hinted = bool(result.get("hinted", hinted))
            new_history = result.get("history", [])
            revealed = bool(row.get("category_revealed", False)) or new_hinted or new_status != "playing"
            new_score = calculate_score(new_status, new_used, new_hinted, cfg["id"])
            now_iso = db.utc_now_iso()

            gold_earned = int(row.get("gold_earned", 0))
            if status == "playing" and new_status in ("won", "lost"):
                gold_earned = catalog.calculate_gold(
                    new_status,
                    cfg["id"],
                    gold_bonus_pct=float(bonuses["gold_bonus_pct"]),
                    midas_active=bool(active_buffs.get("midas_charm")),
                )

            with db.connect(immediate=True) as conn:
                if gold_earned > 0 and status == "playing" and new_status in ("won", "lost"):
                    conn.execute(
                        "UPDATE users SET gold = gold + %s, updated_at = %s WHERE user_id = %s",
                        (gold_earned, now_iso, user_id),
                    )
                finished_at = now_iso if new_status != "playing" else row.get("finished_at")
                updated = conn.execute(
                    """
                    UPDATE games
                    SET
                        history = %s::jsonb,
                        used = %s,
                        hinted = %s,
                        category_revealed = %s,
                        status = %s,
                        score = %s,
                        gold_earned = %s,
                        updated_at = %s,
                        finished_at = %s
                    WHERE game_id = %s
                    RETURNING *
                    """,
                    (
                        json.dumps(new_history),
                        new_used,
                        new_hinted,
                        revealed,
                        new_status,
                        new_score,
                        gold_earned,
                        now_iso,
                        finished_at,
                        game_id,
                    ),
                ).fetchone()
        return self.view_from_row(updated, bonuses=bonuses)

    def use_item(self, user_id: str, game_id: str, item_id: str) -> dict:
        """Consume a battle item once per active quest and immediately apply its effect."""
        clean_id = (item_id or "").strip()
        item = catalog.CONSUMABLES_BY_ID.get(clean_id)
        if not item:
            raise rules.BadMove(f"'{clean_id}' is not a usable consumable item.")

        with self._game_locks.acquire(game_id):
            with db.connect() as conn:
                row = conn.execute(
                    "SELECT * FROM games WHERE game_id = %s AND user_id = %s",
                    (game_id, user_id),
                ).fetchone()
                if not row:
                    raise KeyError(game_id)
                bonuses = self._user_bonuses(conn, user_id)
                inv_row = conn.execute(
                    "SELECT quantity FROM user_inventory WHERE user_id = %s AND item_id = %s",
                    (user_id, clean_id),
                ).fetchone()

            if row["status"] != "playing":
                raise rules.BadMove("Cannot use items after the quest has ended.")
            active_buffs = dict(_parse_json(row.get("active_buffs"), {}))
            if active_buffs.get(clean_id):
                raise rules.BadMove(f"{item['name']} has already been used in this quest.")
            if not inv_row or int(inv_row["quantity"]) < 1:
                raise rules.BadMove(f"You do not have any {item['name']} in your inventory.")

            if clean_id == "elixir_reveal" and bool(row.get("category_revealed", False)):
                raise rules.BadMove("The secret category is already revealed.")
            if clean_id == "oracle_scroll" and bool(row.get("hinted", False)):
                raise rules.BadMove("You already have an active hint in this quest.")

            history = list(_parse_json(row.get("history"), []))
            revealed = bool(row.get("category_revealed", False))
            hinted = bool(row.get("hinted", False))
            max_questions = int(row.get("max_questions") or rules.get_difficulty(row.get("difficulty"))["max_questions"])

            if clean_id == "elixir_reveal":
                revealed = True
                history.append(
                    {"who": "host", "text": f"Aegis Reveal Elixir! The secret category is: {row['category']}."}
                )
            elif clean_id == "hourglass_time":
                max_questions += catalog.HOURGLASS_EXTRA_TURNS
                history.append(
                    {"who": "host", "text": f"Hourglass of Time! +{catalog.HOURGLASS_EXTRA_TURNS} turns added (max {max_questions})."}
                )
            elif clean_id == "oracle_scroll":
                hint_text = generate_hint_text(row["secret_id"])
                hinted = True
                revealed = True
                history.append(
                    {"who": "host", "text": f"Hint (Oracle's Scroll): {hint_text}"}
                )
            elif clean_id == "midas_charm":
                history.append(
                    {"who": "host", "text": "Midas Charm activated! +50% Gold upon victory."}
                )

            active_buffs[clean_id] = True
            now_iso = db.utc_now_iso()

            with db.connect(immediate=True) as conn:
                current_inv = conn.execute(
                    "SELECT quantity FROM user_inventory WHERE user_id = %s AND item_id = %s FOR UPDATE",
                    (user_id, clean_id),
                ).fetchone()
                if not current_inv or int(current_inv["quantity"]) < 1:
                    raise rules.BadMove(f"You do not have any {item['name']} in your inventory.")
                new_qty = int(current_inv["quantity"]) - 1
                if new_qty == 0:
                    conn.execute(
                        "DELETE FROM user_inventory WHERE user_id = %s AND item_id = %s",
                        (user_id, clean_id),
                    )
                else:
                    conn.execute(
                        "UPDATE user_inventory SET quantity = %s WHERE user_id = %s AND item_id = %s",
                        (new_qty, user_id, clean_id),
                    )

                updated = conn.execute(
                    """
                    UPDATE games
                    SET
                        history = %s::jsonb,
                        category_revealed = %s,
                        max_questions = %s,
                        hinted = %s,
                        active_buffs = %s::jsonb,
                        updated_at = %s
                    WHERE game_id = %s
                    RETURNING *
                    """,
                    (
                        json.dumps(history),
                        revealed,
                        max_questions,
                        hinted,
                        json.dumps(active_buffs),
                        now_iso,
                        game_id,
                    ),
                ).fetchone()

        return {
            "game": self.view_from_row(updated, bonuses=bonuses),
            "item_id": clean_id,
            "remaining_quantity": new_qty,
        }

    def leaderboard(self, limit: int = 50) -> list[dict]:
        with db.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    u.in_game_id,
                    u.username,
                    COUNT(g.game_id) FILTER (WHERE g.status IN ('won', 'lost')) AS games_played,
                    COUNT(g.game_id) FILTER (WHERE g.status = 'won') AS wins,
                    MIN(g.used) FILTER (WHERE g.status = 'won') AS best_turns,
                    COALESCE(SUM(g.score) FILTER (WHERE g.status IN ('won', 'lost')), 0) AS total_score
                FROM users u
                LEFT JOIN games g ON g.user_id = u.user_id
                GROUP BY u.user_id, u.in_game_id, u.username
                ORDER BY
                    total_score DESC,
                    wins DESC,
                    best_turns ASC NULLS LAST,
                    u.in_game_id ASC
                LIMIT %s
                """,
                (limit,),
            ).fetchall()

        entries = []
        for idx, row in enumerate(rows, 1):
            games_played = int(row["games_played"] or 0)
            wins = int(row["wins"] or 0)
            win_rate = round((wins / games_played) * 100, 1) if games_played > 0 else 0.0
            entries.append(
                {
                    "rank": idx,
                    "in_game_id": row["in_game_id"],
                    "username": row["username"],
                    "games_played": games_played,
                    "wins": wins,
                    "win_rate": win_rate,
                    "best_turns": int(row["best_turns"])
                    if row["best_turns"] is not None
                    else None,
                    "total_score": int(row["total_score"] or 0),
                }
            )
        return entries


GameStore = PostgresStore
