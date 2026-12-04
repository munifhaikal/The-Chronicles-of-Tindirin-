import json
import subprocess
import sys
import threading
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from twenty import api, crypto, db, llm, mailer, rules, security, settings, user_service
from twenty.game import PostgresStore, Store, calculate_score
from twenty.settings import ROOT


def test_calculate_score_rules():
    assert calculate_score("playing", 5, False) == 0
    assert calculate_score("lost", 20, False) == 0
    assert calculate_score("won", 1, False) == 290
    assert calculate_score("won", 12, True) == 165
    assert calculate_score("won", 20, True) == 85


def test_crypto_roundtrip_and_blind_index(monkeypatch):
    key = crypto.generate_privacy_key()
    monkeypatch.setenv("PRIVACY_KEY", key)

    cipher = crypto.encrypt_text("Player@Example.COM")
    assert cipher != "Player@Example.COM"
    assert crypto.decrypt_text(cipher) == "Player@Example.COM"
    assert crypto.blind_index("  PLAYER@example.com ") == crypto.blind_index(
        "player@example.com"
    )


def test_bcrypt_password_hashing():
    hashed = security.hash_password("StrongPass123!")
    assert hashed.startswith("$2b$")
    assert security.verify_password("StrongPass123!", hashed) is True
    assert security.verify_password("WrongPass", hashed) is False


def test_manage_new_key_cli():
    proc = subprocess.run(
        [sys.executable, str(Path(ROOT) / "manage.py"), "new-key"],
        capture_output=True,
        text=True,
        check=True,
    )
    key = proc.stdout.strip()
    assert len(key) == 44


class _InMemoryHarness:
    """In-memory harness verifying API routing & difficulty switching with zero DB I/O."""

    def __init__(self):
        self.users_by_id: dict[str, dict] = {}
        self.sessions: dict[str, str] = {}
        self.resets: dict[str, dict] = {}
        self.login_failures: dict[str, int] = {}
        self.store = Store()
        self.owners: dict[str, str] = {}
        self.difficulties: dict[str, str] = {}
        self.scores: dict[str, int] = {}
        self.order: list[str] = []

    def register(self, in_game_id, username, email, password, confirm_password):
        cid = in_game_id.strip()
        if not user_service.IN_GAME_ID_RE.fullmatch(cid):
            raise user_service.AuthError("Invalid In-Game ID.", status_code=400)
        if any(u["in_game_id"].lower() == cid.lower() for u in self.users_by_id.values()):
            raise user_service.AuthError("In-Game ID already taken.", status_code=409)
        clean_uname = username.strip()
        if any(u["username"].lower() == clean_uname.lower() for u in self.users_by_id.values()):
            raise user_service.AuthError("Username already taken.", status_code=409)
        norm_email = security.normalize_email(email)
        if any(u["email"] == norm_email for u in self.users_by_id.values()):
            raise user_service.AuthError("Email already exists.", status_code=409)
        if len(password) < 8 or password != confirm_password:
            raise user_service.AuthError("Invalid password.", status_code=400)
        uid = f"USR-{len(self.users_by_id) + 1:03d}"
        rec = {
            "user_id": uid,
            "in_game_id": cid,
            "username": clean_uname,
            "email": norm_email,
            "password": password,
            "created_at": "2026-12-03T00:00:00Z",
        }
        self.users_by_id[uid] = rec
        return user_service.safe_user(rec)

    def login(self, email, password):
        norm = security.normalize_email(email)
        fails = self.login_failures.get(norm, 0)
        if fails >= 5:
            raise user_service.AuthError("Too many attempts.", status_code=429)
        user = next((u for u in self.users_by_id.values() if u["email"] == norm), None)
        if not user or user["password"] != password:
            self.login_failures[norm] = fails + 1
            raise user_service.AuthError("Invalid credentials.", status_code=401)
        self.login_failures[norm] = 0
        tok = f"tok-{uuid.uuid4().hex}"
        self.sessions[tok] = user["user_id"]
        return tok, user_service.safe_user(user)

    def validate(self, tok):
        if not tok or tok not in self.sessions:
            return None
        return user_service.safe_user(self.users_by_id[self.sessions[tok]])

    def logout(self, tok):
        self.sessions.pop(tok, None)

    def update_username(self, user_id, new_username):
        self.users_by_id[user_id]["username"] = new_username.strip()
        return user_service.safe_user(self.users_by_id[user_id])

    def change_password(self, user_id, current_pw, new_pw, confirm_pw, _tok=None):
        u = self.users_by_id[user_id]
        if u["password"] != current_pw:
            raise user_service.AuthError("Wrong current password.", status_code=401)
        if len(new_pw) < 8 or new_pw != confirm_pw:
            raise user_service.AuthError("Invalid new password.", status_code=400)
        u["password"] = new_pw

    def request_reset(self, email):
        norm = security.normalize_email(email)
        sid = f"rst-{uuid.uuid4().hex[:8]}"
        code = "654321"
        self.resets[sid] = {"email": norm, "code": code, "verified": False, "used": False}
        return {
            "message": "Prepared",
            "reset_session_id": sid,
            "email": norm,
            "email_sent": False,
            "demo_code": code,
        }

    def verify_reset(self, sid, code):
        rec = self.resets.get(sid)
        if not rec or rec["used"] or rec["code"] != code:
            raise user_service.AuthError("Invalid code.", status_code=400)
        rec["verified"] = True
        return {"email": rec["email"], "verified": True}

    def complete_reset(self, sid, new_pw, confirm_pw):
        rec = self.resets.get(sid)
        if not rec or not rec["verified"] or rec["used"] or new_pw != confirm_pw:
            raise user_service.AuthError("Cannot reset.", status_code=400)
        user = next((u for u in self.users_by_id.values() if u["email"] == rec["email"]), None)
        if user:
            user["password"] = new_pw
        rec["used"] = True

    def cancel_reset(self, sid):
        if sid in self.resets:
            self.resets[sid]["used"] = True

    def stats(self, user_id):
        return {
            "games_played": 1,
            "wins": 1,
            "losses": 0,
            "active_games": 0,
            "win_rate": 100.0,
            "best_turns": 2,
            "total_score": sum(
                sc for gid, sc in self.scores.items() if self.owners.get(gid) == user_id
            ),
            "rank": 1,
        }

    def create(self, user_id, difficulty="easy", biome="dungeon"):
        cfg = rules.get_difficulty(difficulty)
        gid = self.store.create("elephant")
        self.owners[gid] = user_id
        self.difficulties[gid] = cfg["id"]
        self.scores[gid] = 0
        self.order.append(gid)
        return self._view(gid)

    def set_difficulty(self, user_id, gid, difficulty, biome="dungeon"):
        if self.owners.get(gid) != user_id:
            raise KeyError(gid)
        cfg = rules.get_difficulty(difficulty)
        v = self._view(gid)
        if v["status"] != "playing" or v["used"] > 0:
            raise rules.BadMove("Cannot change difficulty after turns have started.")
        self.difficulties[gid] = cfg["id"]
        return self._view(gid)

    def _view(self, gid):
        cfg = rules.get_difficulty(self.difficulties.get(gid, "easy"))
        v = self.store.view(gid)
        v["difficulty"] = cfg["id"]
        v["biome"] = "dungeon"
        v["enemy"] = cfg["enemy"]
        v["enemy_name"] = cfg["enemy_name"]
        v["max"] = cfg["max_questions"]
        v["hint_after"] = cfg["hint_after"]
        v["hinted"] = bool(self.store.state(gid).get("hinted", False))
        v["score"] = self.scores.get(gid, 0)
        v["created_at"] = "2026-12-03T00:00:00Z"
        v["updated_at"] = "2026-12-03T00:00:00Z"
        v["finished_at"] = None
        return v

    def get_game(self, user_id, gid):
        if self.owners.get(gid) != user_id:
            raise KeyError(gid)
        return self._view(gid)

    def latest_game(self, user_id):
        for gid in reversed(self.order):
            if self.owners.get(gid) == user_id:
                return self._view(gid)
        return None

    def list_games(self, user_id):
        return [
            self._view(gid) for gid in reversed(self.order) if self.owners.get(gid) == user_id
        ]

    def play(self, user_id, gid, turn):
        if self.owners.get(gid) != user_id:
            raise KeyError(gid)
        v = self.store.play(gid, turn)
        hinted = bool(self.store.state(gid).get("hinted", False))
        self.scores[gid] = calculate_score(v["status"], v["used"], hinted)
        return self._view(gid)

    def leaderboard(self):
        rows = []
        for u in self.users_by_id.values():
            total = sum(
                sc
                for gid, sc in self.scores.items()
                if self.owners.get(gid) == u["user_id"]
            )
            rows.append(
                {
                    "in_game_id": u["in_game_id"],
                    "username": u["username"],
                    "games_played": 1,
                    "wins": 1 if total > 0 else 0,
                    "win_rate": 100.0 if total > 0 else 0.0,
                    "best_turns": 2 if total > 0 else None,
                    "total_score": total,
                }
            )
        rows.sort(key=lambda r: (-r["total_score"], r["in_game_id"]))
        for i, r in enumerate(rows, 1):
            r["rank"] = i
        return rows


def test_api_auth_profile_game_and_leaderboard_flow(monkeypatch):
    h = _InMemoryHarness()
    monkeypatch.setattr(llm, "ask", lambda system, user: '{"answer": "yes"}')
    monkeypatch.setattr(user_service, "register_user", h.register)
    monkeypatch.setattr(user_service, "login_user", h.login)
    monkeypatch.setattr(user_service, "validate_session", h.validate)
    monkeypatch.setattr(user_service, "revoke_session", h.logout)
    monkeypatch.setattr(user_service, "update_username", h.update_username)
    monkeypatch.setattr(user_service, "change_password", h.change_password)
    monkeypatch.setattr(user_service, "request_password_reset", h.request_reset)
    monkeypatch.setattr(user_service, "verify_reset_code", h.verify_reset)
    monkeypatch.setattr(user_service, "complete_password_reset", h.complete_reset)
    monkeypatch.setattr(user_service, "cancel_password_reset", h.cancel_reset)
    monkeypatch.setattr(user_service, "get_user_stats", h.stats)
    monkeypatch.setattr(api, "pg_store", h)

    client = TestClient(api.app)

    assert client.get("/me").status_code == 401
    assert client.post("/games").status_code == 401

    r1 = client.post(
        "/auth/register",
        json={
            "in_game_id": "AcePlayer",
            "username": "Ace",
            "email": "ace@example.test",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert r1.status_code == 201
    assert r1.json()["user"]["in_game_id"] == "AcePlayer"

    dup = client.post(
        "/auth/register",
        json={
            "in_game_id": "aceplayer",
            "username": "Other",
            "email": "other@example.test",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert dup.status_code == 409

    for _ in range(5):
        bad = client.post(
            "/auth/login", json={"email": "ace@example.test", "password": "wrong"}
        )
        assert bad.status_code == 401
    locked = client.post(
        "/auth/login", json={"email": "ace@example.test", "password": "wrong"}
    )
    assert locked.status_code == 429

    fp = client.post("/auth/forgot-password", json={"email": "ace@example.test"})
    assert fp.status_code == 200
    sid = fp.json()["reset_session_id"]
    code = fp.json()["demo_code"]
    assert (
        client.post(
            "/auth/verify-reset-code", json={"reset_session_id": sid, "code": code}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/auth/reset-password",
            json={
                "reset_session_id": sid,
                "new_password": "NewPassword1!",
                "confirm_password": "NewPassword1!",
            },
        ).status_code
        == 200
    )

    h.login_failures.clear()
    login_res = client.post(
        "/auth/login", json={"email": "ace@example.test", "password": "NewPassword1!"}
    )
    assert login_res.status_code == 200
    headers = {"Authorization": f"Bearer {login_res.json()['token']}"}

    upd = client.patch("/me/username", json={"username": "AceRenamed"}, headers=headers)
    assert upd.status_code == 200
    assert upd.json()["user"]["username"] == "AceRenamed"

    chg = client.post(
        "/me/change-password",
        json={
            "current_password": "NewPassword1!",
            "new_password": "FinalPassword9!",
            "confirm_password": "FinalPassword9!",
        },
        headers=headers,
    )
    assert chg.status_code == 200

    game = client.post("/games", headers=headers).json()
    gid = game["id"]
    ask = client.post(
        f"/games/{gid}/ask", json={"text": "Does it have a trunk?"}, headers=headers
    )
    assert ask.status_code == 200
    assert ask.json()["answer"] is None

    win = client.post(
        f"/games/{gid}/guess", json={"text": "an elephant"}, headers=headers
    )
    assert win.status_code == 200
    assert win.json()["status"] == "won"
    assert win.json()["score"] == 280

    lb = client.get("/leaderboard", headers=headers)
    assert lb.status_code == 200
    assert lb.json()["my_rank"] == 1
    assert lb.json()["entries"][0]["total_score"] == 280

    hard_game = client.post(
        "/games", json={"difficulty": "hard"}, headers=headers
    ).json()
    assert hard_game["difficulty"] == "hard"
    assert hard_game["enemy"] == "guardian"
    assert hard_game["max"] == 12

    switched = client.patch(
        f"/games/{hard_game['id']}/difficulty",
        json={"difficulty": "medium"},
        headers=headers,
    )
    assert switched.status_code == 200
    assert switched.json()["enemy"] == "shaman"
    assert switched.json()["max"] == 15


def test_cors_allows_local_ports_and_blocks_external_origins():
    client = TestClient(api.app)

    ok_preflight = client.options(
        "/auth/register",
        headers={
            "Origin": "http://localhost:3001",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert ok_preflight.status_code == 200
    assert ok_preflight.headers.get("access-control-allow-origin") == "http://localhost:3001"

    blocked_preflight = client.options(
        "/auth/register",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert blocked_preflight.status_code == 400
    assert "access-control-allow-origin" not in blocked_preflight.headers


def _configure_isolated_sqlite(monkeypatch, tmp_path: Path):
    """Point database & settings.json at a temporary SQLite folder and clear env overrides."""
    monkeypatch.setenv("TWENTY_DATA_DIR", str(tmp_path))
    for var in (
        "DATABASE_URL",
        "DB_BACKEND",
        "PRIVACY_KEY",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "SMTP_EMAIL",
        "SMTP_PASSWORD",
        "SMTP_HOST",
        "SMTP_PORT",
        "GMAIL_ADDRESS",
        "GMAIL_APP_PASSWORD",
    ):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(api, "pg_store", PostgresStore())
    db.apply_schema()


def _mock_llm_reply(system: str, user: str) -> str:
    if "one sentence hint" in system:
        return '{"hint": "It has four thick legs and lives in Asia or Africa."}'
    return '{"answer": "yes"}'


def test_sqlite_setup_endpoints_masking_and_local_guard(monkeypatch, tmp_path):
    _configure_isolated_sqlite(monkeypatch, tmp_path)
    monkeypatch.setattr(
        llm,
        "test_openai_key",
        lambda api_key, model="gpt-4o-mini": {"ok": True, "model": model},
    )
    monkeypatch.setattr(
        mailer,
        "send_test_email",
        lambda email_address, app_password, smtp_host="", smtp_port=None: (
            f"Mail server accepted the e-mail for {email_address}."
        ),
    )

    client = TestClient(api.app)

    # Health & initial unconfigured status
    assert client.get("/health").json() == {"status": "ok", "db_backend": "sqlite"}
    initial = client.get("/setup/status")
    assert initial.status_code == 200
    assert initial.json()["configured"] is False
    assert initial.json()["openai_key_masked"] == ""

    # Saving without OpenAI key is rejected
    assert client.post("/setup/save", json={"skip_email": True}).status_code == 400

    # Test key & test email succeed
    assert (
        client.post(
            "/setup/test-openai",
            json={"api_key": "sk-test-secret-9876", "model": "gpt-4o-mini"},
        ).json()
        == {"ok": True, "model": "gpt-4o-mini"}
    )
    assert (
        client.post(
            "/setup/test-email",
            json={"email_address": "hero@gmail.com", "app_password": "abcd efgh ijkl mnop"},
        ).status_code
        == 200
    )

    # Save OpenAI key + Gmail app password into settings.json
    saved = client.post(
        "/setup/save",
        json={
            "openai_api_key": "sk-test-secret-9876",
            "openai_model": "gpt-4o-mini",
            "email_address": "hero@gmail.com",
            "email_app_password": "abcd efgh ijkl mnop",
            "skip_email": False,
        },
    )
    assert saved.status_code == 200
    payload = saved.json()
    assert payload["configured"] is True
    assert payload["openai_key_configured"] is True
    assert payload["openai_key_masked"] == "••••9876"
    assert "sk-test-secret-9876" not in json.dumps(payload)
    assert "abcdefghijklmnop" not in json.dumps(payload)
    assert payload["email_configured"] is True
    assert payload["smtp_host"] == "smtp.gmail.com"
    assert payload["smtp_port"] == 465

    # Skip email turns off password-reset email config
    skipped = client.post("/setup/save", json={"skip_email": True})
    assert skipped.status_code == 200
    assert skipped.json()["email_configured"] is False
    assert skipped.json()["openai_key_masked"] == "••••9876"

    # Settings file lives inside TWENTY_DATA_DIR
    settings_path = tmp_path / "settings.json"
    assert settings_path.exists()
    assert settings.load_saved_settings()["OPENAI_API_KEY"] == "sk-test-secret-9876"

    # External Origin is rejected with 403
    blocked = client.get("/setup/status", headers={"Origin": "https://evil.example.com"})
    assert blocked.status_code == 403


def test_sqlite_rpg_economy_loadout_consumables_and_immutability(monkeypatch, tmp_path):
    _configure_isolated_sqlite(monkeypatch, tmp_path)
    monkeypatch.setattr(llm, "ask", _mock_llm_reply)
    monkeypatch.setattr(PostgresStore, "_pick_secret_for_user", lambda self, conn, uid: "elephant")

    client = TestClient(api.app)

    # Register player 1 in SQLite
    reg1 = client.post(
        "/auth/register",
        json={
            "in_game_id": "DragonSlayer_1",
            "username": "KnightArthur",
            "email": "arthur@example.test",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert reg1.status_code == 201
    user1 = reg1.json()["user"]
    assert user1["gold"] == 100
    assert user1["equipped_armor"] == "iron_plate"
    assert user1["equipped_sword"] == "steel_broadsword"
    assert user1["equipped_pet"] == "none"

    # Duplicate In-Game ID (case-insensitive) & duplicate Username (case-insensitive) return 409
    assert (
        client.post(
            "/auth/register",
            json={
                "in_game_id": "dragonslayer_1",
                "username": "UniqueName",
                "email": "b1@example.test",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/auth/register",
            json={
                "in_game_id": "HeroTwo",
                "username": "knightarthur",
                "email": "b2@example.test",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        ).status_code
        == 409
    )

    # SQLite trigger prevents updating in_game_id directly
    with pytest.raises(db.ImmutableFieldError):
        with db.connect(immediate=True) as conn:
            conn.execute(
                "UPDATE users SET in_game_id = %s WHERE user_id = %s",
                ("HackedId", user1["user_id"]),
            )

    # Register second user so we can test username update uniqueness conflict
    client.post(
        "/auth/register",
        json={
            "in_game_id": "Merlin99",
            "username": "MageMerlin",
            "email": "merlin@example.test",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )

    tok = client.post(
        "/auth/login", json={"email": "arthur@example.test", "password": "Password123!"}
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    # Cannot rename username to Merlin's username (case-insensitive)
    assert (
        client.patch("/me/username", json={"username": "magemerlin"}, headers=headers).status_code
        == 409
    )
    # Can adjust own username casing
    assert (
        client.patch("/me/username", json={"username": "knightArthur"}, headers=headers).status_code
        == 200
    )

    # Shop catalog & affordability checks
    shop = client.get("/shop", headers=headers)
    assert shop.status_code == 200
    assert shop.json()["gold"] == 100

    # Cannot afford 350 Gold armor with 100 Gold
    assert (
        client.post("/shop/buy", json={"item_id": "royal_paladin"}, headers=headers).status_code
        == 409
    )
    # Cannot equip unowned gear
    assert (
        client.post("/inventory/equip", json={"item_id": "elven_blade"}, headers=headers).status_code
        == 409
    )

    # Win 3 Hard quests quickly to earn Gold (175 each -> 100 + 525 = 625 Gold)
    for _ in range(3):
        g = client.post("/games", json={"difficulty": "hard"}, headers=headers).json()
        assert g["category"] == "Unknown"
        assert g["enemy"] == "guardian"
        assert g["max"] == 12
        won = client.post(f"/games/{g['id']}/ask", json={"text": "elephant"}, headers=headers)
        assert won.status_code == 200
        assert won.json()["status"] == "won"
        assert won.json()["gold_earned"] == 175
        assert won.json()["category"] == "animal"
        assert won.json()["category_revealed"] is True

    me = client.get("/me", headers=headers).json()
    assert me["user"]["gold"] == 625

    # Buy Royal Paladin Plate (350, +1 turn), Elven Blade (120, +5% Gold), and 1 of each affordable consumable?
    # Total after gear: 625 - 350 - 120 = 155 Gold.
    buy_armor = client.post("/shop/buy", json={"item_id": "royal_paladin"}, headers=headers)
    assert buy_armor.status_code == 200
    assert buy_armor.json()["gold"] == 275

    # Duplicate non-consumable purchase returns 409
    assert (
        client.post("/shop/buy", json={"item_id": "royal_paladin"}, headers=headers).status_code
        == 409
    )

    buy_sword = client.post("/shop/buy", json={"item_id": "elven_blade"}, headers=headers)
    assert buy_sword.status_code == 200
    assert buy_sword.json()["gold"] == 155

    # Win one more hard quest (base 175 * 1.05 = 184 Gold -> 155 + 184 = 339 -> wait until we equip!)
    assert client.post("/inventory/equip", json={"item_id": "royal_paladin"}, headers=headers).status_code == 200
    equip_res = client.post("/inventory/equip", json={"item_id": "elven_blade"}, headers=headers)
    assert equip_res.status_code == 200
    assert equip_res.json()["bonuses"] == {
        "extra_turns": 1,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.05,
    }

    # Win one hard quest with gear equipped (+5% Gold: round(175 * 1.05) = 184 Gold, total = 339 Gold)
    gear_game = client.post("/games", json={"difficulty": "hard"}, headers=headers).json()
    assert gear_game["max"] == 13  # 12 + 1 from Royal Paladin Plate
    win_gear = client.post(f"/games/{gear_game['id']}/ask", json={"text": "is it an elephant?"}, headers=headers)
    assert win_gear.status_code == 200
    assert win_gear.json()["gold_earned"] == 184

    # Earn one more win (339 + 184 = 523 Gold) to buy all 4 consumables (60+80+100+120 = 360 Gold)
    g_extra = client.post("/games", json={"difficulty": "hard"}, headers=headers).json()
    client.post(f"/games/{g_extra['id']}/ask", json={"text": "elephant"}, headers=headers)

    for cid in ("elixir_reveal", "hourglass_time", "oracle_scroll", "midas_charm"):
        res = client.post("/shop/buy", json={"item_id": cid, "quantity": 1}, headers=headers)
        assert res.status_code == 200

    inv = client.get("/inventory", headers=headers).json()
    assert inv["gold"] == 523 - 360
    assert all(c["quantity"] == 1 for c in inv["consumables"])

    # Create quest & test all 4 consumables (each max once per quest)
    q = client.post("/games", json={"difficulty": "medium"}, headers=headers).json()
    qid = q["id"]
    assert q["category"] == "Unknown"
    assert q["max"] == 16  # 15 + 1 from Royal Paladin Plate

    # 1. elixir_reveal
    u1 = client.post(f"/games/{qid}/use-item", json={"item_id": "elixir_reveal"}, headers=headers)
    assert u1.status_code == 200
    assert u1.json()["game"]["category"] == "animal"
    assert u1.json()["game"]["category_revealed"] is True
    assert u1.json()["remaining_quantity"] == 0
    assert (
        client.post(f"/games/{qid}/use-item", json={"item_id": "elixir_reveal"}, headers=headers).status_code
        == 409
    )

    # 2. hourglass_time (+3 turns -> 19)
    u2 = client.post(f"/games/{qid}/use-item", json={"item_id": "hourglass_time"}, headers=headers)
    assert u2.status_code == 200
    assert u2.json()["game"]["max"] == 19
    assert (
        client.post(f"/games/{qid}/use-item", json={"item_id": "hourglass_time"}, headers=headers).status_code
        == 409
    )

    # 3. oracle_scroll (free hint, used stays 0)
    u3 = client.post(f"/games/{qid}/use-item", json={"item_id": "oracle_scroll"}, headers=headers)
    assert u3.status_code == 200
    assert u3.json()["game"]["hinted"] is True
    assert u3.json()["game"]["used"] == 0
    assert "Hint (Oracle's Scroll):" in u3.json()["game"]["history"][-1]["text"]

    # 4. midas_charm (+50% win Gold stacked with +5% Elven Blade -> round(100 * 1.55) = 155 Gold)
    u4 = client.post(f"/games/{qid}/use-item", json={"item_id": "midas_charm"}, headers=headers)
    assert u4.status_code == 200
    assert u4.json()["game"]["active_buffs"]["midas_charm"] is True

    midas_win = client.post(f"/games/{qid}/ask", json={"text": "elephant"}, headers=headers)
    assert midas_win.status_code == 200
    assert midas_win.json()["status"] == "won"
    assert midas_win.json()["gold_earned"] == 155

    # Loss grants 10 consolation Gold
    loss_game = client.post("/games", json={"difficulty": "hard"}, headers=headers).json()
    for i in range(loss_game["max"]):
        last = client.post(
            f"/games/{loss_game['id']}/ask", json={"text": f"Question {i}?"}, headers=headers
        )
    assert last.status_code == 200
    assert last.json()["status"] == "lost"
    assert last.json()["gold_earned"] == 10

    # Multi-biome quest launches biome-specific boss
    forest_game = client.post(
        "/games", json={"biome": "forest", "difficulty": "hard"}, headers=headers
    )
    assert forest_game.status_code == 200
    assert forest_game.json()["biome"] == "forest"
    assert forest_game.json()["enemy"] == "treant"
    assert forest_game.json()["enemy_name"] == "Ancient Treant"


def test_sqlite_per_game_concurrency_lock_returns_409(monkeypatch, tmp_path):
    _configure_isolated_sqlite(monkeypatch, tmp_path)
    monkeypatch.setattr(rules, "pick_secret", lambda: "elephant")

    client = TestClient(api.app)
    client.post(
        "/auth/register",
        json={
            "in_game_id": "LockTester",
            "username": "LockTester",
            "email": "lock@example.test",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    tok = client.post(
        "/auth/login", json={"email": "lock@example.test", "password": "Password123!"}
    ).json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}
    gid = client.post("/games", headers=headers).json()["id"]

    entered = threading.Event()
    release = threading.Event()

    def slow_ask(system: str, user: str) -> str:
        entered.set()
        release.wait(timeout=5.0)
        return '{"answer": "yes"}'

    monkeypatch.setattr(llm, "ask", slow_ask)

    results = {}

    def first_worker():
        results["first"] = client.post(
            f"/games/{gid}/ask", json={"text": "Is it an animal?"}, headers=headers
        )

    t = threading.Thread(target=first_worker, daemon=True)
    t.start()
    assert entered.wait(timeout=3.0)

    duplicate = client.post(
        f"/games/{gid}/ask", json={"text": "Is it grey?"}, headers=headers
    )
    assert duplicate.status_code == 409

    release.set()
    t.join(timeout=5.0)
    assert results["first"].status_code == 200
