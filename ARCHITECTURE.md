# Architecture: Chronicles of Tindirin

Overview of how the Nuxt 4 frontend connects to the FastAPI backend, LangGraph engine, OpenAI API, and database across both **source development** and **installed player** modes.

---

## 1. Deployment Layouts

### Source Development Mode (Two Servers or Unified)
```
Browser
  ├── Dev Server (localhost:3000, Nuxt 4 / Nitro proxy /api/*)
  │     └──▶ FastAPI Backend (127.0.0.1:8401)
  │            ├──▶ Embedded SQLite (%APPDATA%/ChroniclesOfTindirin/twenty_questions.db)
  │            │    or PostgreSQL (DATABASE_URL)
  │            └──▶ LangGraph Engine ─▶ twenty/llm.py ─▶ OpenAI Chat API
  └── Unified Local Server (127.0.0.1:8401 serving frontend/.output/public directly)
```

### Installed Player Mode (One-Click Executable)
```
ChroniclesOfTindirin.exe / .AppImage (launcher.py)
  └── Starts FastAPI on 127.0.0.1:<free_port> and opens browser
        ├── Serves static SPA from bundled frontend/.output/public/
        ├── Reads OpenAI key & optional SMTP from per-user settings.json
        ├── Persists accounts, inventory, and quests in embedded SQLite
        └── Executes LangGraph turns against OpenAI API
```
In the installed build there is no Node.js runtime or separate Nuxt proxy: FastAPI handles both API routes (`/auth/*`, `/games/*`, `/shop/*`, `/inventory/*`, `/me/*`, `/setup/*`, `/leaderboard`) and static SPA assets (`/{full_path:path}`). Unknown API prefixes under reserved paths return `404` before falling back to `index.html`.

---

## 2. Step-by-Step Turn Flow (`Ask Question`)

| Step | Location | Action |
|---|---|---|
| 1 | `frontend/app/pages/play.vue` | Player submits a question in the Oracle Chronicle bar; `play.vue` triggers `audio.playCast()` and calls `useGameStore().askQuestion(text)`. |
| 2 | `frontend/app/stores/game.ts` & `composables/useApi.ts` | Sends `POST /games/{game_id}/ask` (or `/api/...` in dev) with `{ text }` and HttpOnly session cookie. |
| 3 | `twenty/api.py` (`_require_local_origin` + `CurrentUserDep`) | Validates origin header (`127.0.0.1` / `localhost`), resolves `session_token` cookie into an authenticated user, and enforces `65 KB` request size limits. |
| 4 | `twenty/game.py` (`PostgresStore.play`) | Acquires a non-blocking per-game lock (`_GameLockRegistry`, returning `409 Conflict` on double-submit), validates game state, and invokes the compiled LangGraph graph. |
| 5 | `twenty/graph.py` (`route` -> `answer_question`) | Checks direct guesses first (`rules.is_direct_guess`); otherwise calls OpenAI via `ask_json(..., Reply)` to get `answer` + hidden `closeness` (`0–100`). |
| 6 | `twenty/llm.py` & `twenty/meter.py` | Wraps structured JSON output with retry-on-bad-JSON (`BadReply` -> safe `"unsure"` fallback) and logs tokens + latency metrics. |
| 7 | `twenty/game.py` & `twenty/db.py` | Updates `history`, `used`, `status`, `score`, and Gold awards atomically inside SQLite/PostgreSQL; increments user Gold when a quest finishes. |
| 8 | `frontend/app/pages/play.vue` & `utils/attacks.ts` | Inspects the latest `host` reply + hidden `last_closeness` to choose either a closeness-scaled player finisher (`hero-to-mage`) or boss counter-attack (`mage-to-hero`). |
| 9 | `frontend/app/components/MedievalStage.vue` & `useAudio.ts` | Plays animated sprite strips (`48x48` Hero & Bosses, `32x32` VFX & Pets), trauma screen shake, hitstop flash, turn-crystal crack animation, and Web Audio SFX. |

---

## 3. API Endpoints

| Endpoint(s) | Purpose |
|---|---|
| `GET /health` | Service health + database backend check (`sqlite` or `postgres`). |
| `GET /setup/status`, `POST /setup/test-key`, `POST /setup/test-email`, `POST /setup/save` | Local-only first-run configuration & Settings modal (`settings.json`); never returns raw secrets. |
| `POST /auth/register`, `POST /auth/login`, `POST /auth/logout` | Account creation, password verification (`bcrypt`), and HttpOnly session cookie lifecycle. |
| `POST /auth/forgot-password`, `POST /auth/verify-reset`, `POST /auth/reset-password`, `POST /auth/cancel-reset` | 6-digit email password recovery flow (reports disabled cleanly if player skipped email). |
| `GET /me`, `POST /me/username`, `POST /me/password`, `POST /me/delete` | Player profile stats, Gold balance, Rank, bonuses, and account management. |
| `GET /games`, `POST /games`, `GET /games/latest`, `GET /games/{game_id}`, `PATCH /games/{game_id}/difficulty` | Start quests across 7 realms / 21 bosses, resume quests, or change boss tier before turn 1. |
| `POST /games/{game_id}/ask`, `POST /games/{game_id}/guess`, `POST /games/{game_id}/hint`, `POST /games/{game_id}/use-item` | Execute turns, consume hints, and activate mid-battle Consumable Belt items. |
| `GET /shop`, `POST /shop/buy`, `GET /inventory`, `POST /inventory/equip` | Browse/buy Armor, Swords, Pets, and Consumables; equip owned loadout. |
| `GET /leaderboard` | Ranked leaderboard ordered by lifetime Glory and wins. |

---

## 4. Security & Privacy Protections
- **Secrets Stay Backend-Only:** `OPENAI_API_KEY`, SMTP app passwords, and `PRIVACY_KEY` live only in `.env` (dev) or per-user `settings.json` with owner-only POSIX permissions (`0600`). Browsers receive only masked last-4 previews.
- **Encrypted PII at Rest:** Emails and normalized blind-index lookups use Fernet encryption (`cryptography`) and keyed HMAC-SHA256 digests (`twenty/crypto.py`).
- **Session & Origin Safety:** Auth uses `HttpOnly`, `SameSite=Lax` session cookies, local-origin CSRF verification, and localhost-only `/setup/*` binding (`403` on non-local origins).
- **Hidden Secret & Prompt Guard:** `secret_id` and true `answer` stay on the server until a quest finishes (`won`/`lost`), `category` shows `"Unknown"` until unlocked, and player questions are isolated as user input.
