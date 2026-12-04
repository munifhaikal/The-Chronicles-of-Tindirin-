# Twenty Questions: Chronicles of Tindirin — Architecture & Implementation Guide

A dark-fantasy medieval RPG take on **Twenty Questions** powered by **FastAPI**, **LangGraph**, **PostgreSQL**, and **Nuxt 4**. Players duel AI-controlled bosses across 7 realms by asking Yes/No questions or launching direct guesses inside a unified 2D indie combat arena, earning **Glory** (for the Hall of Champions leaderboard) and **Gold** (for Armor, Swords, Pets, and Battle Items).

---

## 1. Project Overview & Goals

### Core Gameplay Loop
- **Mystery & Combat Combined:** Every quest locks in a secret word (`Person`, `Place`, or `Thing`), initially hidden as **`Unknown`**. The category is only revealed once a hint unlocks, the player uses an **Aegis Reveal Elixir**, or the quest concludes.
- **Unified Input & Instant Win:** Players ask Yes/No questions or type a direct guess directly in the Quest Log (`POST /games/{game_id}/ask` handles both via `is_direct_guess` and LangGraph routing). Guessing the exact secret word wins immediately with a medieval projectile finisher (`Fireball`, `Sunfire Arrow`, `Holy Sword`, `Siege Catapult`, `Lightning Bolt`, or `Arcane Lance` scaled to semantic correlation).
- **Enemy Counter-Attacks:** Every non-winning question or wrong guess triggers an enemy counter-attack in the 2D arena, advancing the turn counter toward the difficulty's maximum turn limit.
- **Two-Currency Progression:**
  - **Glory (Leaderboard Score):** Lifetime `SUM(games.score)` across won quests determines global ranking and Medieval Rank Titles (`Knight` → `King`). Spending Gold never reduces Glory.
  - **Gold (Spendable Wallet):** Earned from quests and spent in the Merchant's Shop on **Armor**, **Swords**, **Pets**, and single-use **Battle Items**.

### Who Decides What (Deterministic Engine vs. LLM)

| Concern | Owner | Mechanism |
| :--- | :--- | :--- |
| Secret word selection & category | **LLM** (`twenty/llm.py`) | Structured `SecretPick` generation with diversity guidance |
| Yes/No answers, `closeness` (`0–100`), & hints | **LLM** (`twenty/llm.py`) | `OracleAnswer` with calibrated semantic proximity and subtle clue |
| Direct-guess detection & instant-win check | **Deterministic** (`twenty/rules.py`, `twenty/graph.py`) | Normalized string matching + LangGraph conditional routing |
| Turn limits, hint unlock threshold, & difficulty multipliers | **Deterministic** (`twenty/rules.py`) | `DIFFICULTIES` table (`easy`: 20, `medium`: 15, `hard`: 12) + gear modifiers |
| Glory score & Gold rewards | **Deterministic** (`twenty/game.py`) | Server-side calculation (`calculate_score`, equipment/item bonuses) |
| Shop purchases, inventory ownership, & equip state | **Deterministic** (`twenty/catalog.py`, `twenty/shop_service.py`) | Server-authoritative catalog + PostgreSQL `FOR UPDATE` transactions |
| Passwords, sessions, PII encryption, & 6-digit OTP resets | **Deterministic** (`twenty/crypto.py`, `twenty/security.py`) | `scrypt`, HMAC-SHA256 blind indexes, AES-256-GCM, SHA-256 session tokens |

---

## 2. System Architecture & Repository Layout

```mermaid
flowchart LR
    UI["Nuxt 4 Frontend (Vue 3 / Tailwind)"] -->|"REST + Bearer Token"| API["FastAPI Backend (twenty/api.py)"]
    API --> AUTH["Security & User Service (scrypt / AES-256-GCM)"]
    API --> ENGINE["LangGraph Engine (twenty/graph.py)"]
    API --> SHOP["Catalog & Shop Service (Phase 6 Planned)"]
    ENGINE --> LLM["Gemini / OpenAI-Compatible LLM (twenty/llm.py)"]
    AUTH --> PG["PostgreSQL (twenty/db.py)"]
    ENGINE --> PG
    SHOP --> PG
```

### Repository Layout

```text
Week 6/Game/
├── .env.example                 # Template environment configuration (no secrets)
├── .gitignore                   # Ignores .env, caches, build artifacts
├── documentation.md             # This architecture & roadmap document
├── main.py                      # FastAPI + Uvicorn entry point (reload=True default)
├── manage.py                    # CLI management: new-key, setup-db
├── play.py                      # Standalone terminal CLI mode
├── requirements.txt             # Python dependencies
├── twenty/
│   ├── __init__.py
│   ├── api.py                   # FastAPI app, CORS, lifespan schema init, REST routes
│   ├── catalog.py               # [Phase 6] Armor, Sword, Pet, Consumable & [Phase 7] Biome definitions
│   ├── crypto.py                # AES-256-GCM cipher & HMAC-SHA256 blind indexing
│   ├── db.py                    # Threaded PostgreSQL connection pool & schema runner
│   ├── game.py                  # Store / PostgresStore, scoring, turn & difficulty persistence
│   ├── graph.py                 # LangGraph StateGraph (ask / guess / hint / instant-win)
│   ├── llm.py                   # Structured LLM prompts & retry wrappers
│   ├── mailer.py                # SMTP / console dev OTP delivery for 6-digit reset codes
│   ├── meter.py                 # Token/latency usage & cost tracking
│   ├── models.py                # Pydantic/TypedDict game models & state definitions
│   ├── report.py                # CLI/summary formatting helpers
│   ├── rules.py                 # DIFFICULTIES, normalization, is_direct_guess, win checks
│   ├── schema.sql               # Idempotent PostgreSQL DDL + safe ALTER migrations
│   ├── security.py              # scrypt password hashing, Bearer tokens, rate limits
│   ├── settings.py              # Pydantic settings loader from .env
│   ├── shop_service.py          # [Phase 6] Transactional Gold wallet, shop, equip & use-item logic
│   └── user_service.py          # Registration, login, profile updates, 3-step password reset
├── tests/
│   ├── test_game.py             # Core engine, rules & scoring tests
│   └── test_fullstack.py        # Auth, crypto, API & game lifecycle tests
└── frontend/
    ├── nuxt.config.ts
    ├── package.json
    ├── tsconfig.json
    └── app/
        ├── assets/css/main.css              # Medieval typography, stone textures, keyframes
        ├── middleware/auth.global.ts        # Auth & guest route guards
        ├── composables/
        │   ├── useApi.ts                    # Typed $fetch wrapper with Bearer auth
        │   ├── useAuth.ts                   # Session state, login/register/logout, profile
        │   ├── useGame.ts                   # Active quest, combat FX state, difficulty switching
        │   └── useShop.ts                   # [Phase 6] Gold balance, catalog, inventory & loadout
        ├── utils/
        │   ├── attacks.ts                   # Medieval player projectile & boss counter-attack FX
        │   └── ranks.ts                     # Knight → King rank title tiers
        ├── components/
        │   ├── AppNav.vue                   # Sticky medieval top bar (+ Gold pill in Phase 6)
        │   ├── DungeonAuthFrame.vue         # Shared dark-stone auth shell
        │   ├── HeroSprite.vue               # [Phase 6] Layered Armor + Sword + Pet SVG hero
        │   ├── MedievalStage.vue            # 2D dungeon/biome arena, hero vs. boss, FX animations
        │   └── WinCelebration.vue           # Victory modal + confetti + Glory/Gold breakdown
        └── pages/
            ├── index.vue                    # Current: Arena | [Phase 6]: Home Hub
            ├── play.vue                     # [Phase 6] Dedicated 3-column Quest Arena
            ├── shop.vue                     # [Phase 6] Merchant's Shop
            ├── inventory.vue                # [Phase 6] Hero Armory & Loadout
            ├── map.vue                      # [Phase 7] 7-Realm World Map
            ├── leaderboard.vue              # Hall of Champions
            ├── profile.vue                  # Account settings & recent quests
            ├── login.vue                    # Sign in
            ├── register.vue                 # Create player account
            └── forgot-password.vue          # 3-step 6-digit OTP reset flow
```

---

## 3. World Map Realms, Difficulties & 21 Bosses

### Difficulty Tiers (`twenty/rules.py`)

| Difficulty | Max Turns (Base) | Hint Unlocks After | Score Multiplier | Base Gold on Win (Phase 6 Planned) |
| :--- | :--- | :--- | :--- | :--- |
| **Easy** | `20` turns | `10` turns used | `1.0x` | `50` Gold |
| **Medium** | `15` turns | `8` turns used | `1.5x` | `100` Gold |
| **Hard** | `12` turns | `6` turns used | `2.0x` | `175` Gold |

> Loss consolation reward (Phase 6 Planned): `10` Gold so players can gradually afford consumables or save toward entry gear even after a defeat.

### 7 Realms & 21 Bosses (`biome` — Updated Dungeon in Phase 6, Full 7 Realms in Phase 7)

The current build uses the **Dungeon** arena with legacy enemy keys (`mage`, `dragon`, `devil`). Starting in **Phase 6**, Dungeon bosses update to `Crypt Skeleton`, `Dark Shaman`, and `Dungeon Guardian`, while **Phase 7** unlocks all 7 realms (21 unique bosses, custom backgrounds, and thematic enemy counter-attacks):

| Realm (`biome`) | Phase | Easy Boss (Attack FX) | Medium Boss (Attack FX) | Hard Boss (Attack FX) | Arena Atmosphere |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Dungeon** (`dungeon`) | Phase 6 Update | **Crypt Skeleton** *(Bone Throw)* | **Dark Shaman** *(Cursed Hex)* | **Dungeon Guardian** *(Runic Slam)* | Torchlit obsidian stone brick & iron chains |
| **Whispering Forest** (`forest`) | Phase 7 | **Forest Goblin** *(Poison Dart)* | **Dire Wolf** *(Shadow Fang)* | **Ancient Treant** *(Thorn Barrage)* | Mossy oaks, drifting fireflies, emerald mist |
| **Moonlit Lake** (`lake`) | Phase 7 | **River Siren** *(Tidal Song)* | **Frost Serpent** *(Aqua Fang)* | **Abyssal Kraken** *(Tidal Crush)* | Rippling silver water, floating reeds, dock |
| **Obsidian Castle** (`castle`) | Phase 7 | **Cursed Knight** *(Spectral Slash)* | **Court Warlock** *(Arcane Orb)* | **Shadow King** *(Royal Execution)* | Gothic arches, stained glass, crimson banners |
| **Snowy Field** (`snowy_field`) | Phase 7 | **Frost Imp** *(Icicle Shard)* | **Ice Yeti** *(Blizzard Smash)* | **Glacier Wyrm** *(Permafrost Breath)* | Drifting snow, pine silhouettes, aurora sky |
| **Sunscorched Desert** (`desert`) | Phase 7 | **Sand Scorpion** *(Venom Sting)* | **Tomb Mummy** *(Dust Curse)* | **Golden Sphinx** *(Solar Beam)* | Rolling dunes, sandstone obelisks, heat shimmer |
| **Tindirin** (`tindirin`) | Phase 7 | **Ember Mage** *(Cinder Bolt)* | **Crimson Dragon** *(Dragonfire Breath)* | **Abyssal Devil** *(Hellfire Trident)* | Volcanic basalt spires & glowing magma rivers |

---

## 4. Gold Economy, Equipment Loadout & Consumables (Phase 6 Planned)

All item stats, costs, and effects are defined server-side in `twenty/catalog.py`. Equipment changes both the visual `HeroSprite.vue` composition and deterministic quest modifiers.

### Armor Slot (`equipped_armor`)

| ID | Name | Cost | Visual Style | Gameplay Effect |
| :--- | :--- | :--- | :--- | :--- |
| `iron_plate` | **Iron Plate** | Free (Default) | Classic steel chestplate & crimson cape | Standard baseline stats |
| `emerald_cloak` | **Emerald Ranger Cloak** | `150` Gold | Forest-green hooded mantle & leather pauldrons | `+10%` Gold earned per quest |
| `royal_paladin` | **Royal Paladin Plate** | `350` Gold | Gilded silver plate & white-gold banner cloak | `+1` extra turn on every quest |
| `shadow_vestments` | **Shadow Vestments** | `500` Gold | Obsidian assassin shroud with violet trim | Hint unlocks `1` turn earlier |
| `dragonbone_aegis` | **Dragonbone Aegis** | `800` Gold | Crimson dragon-scale armor & horned crest | `+1` extra turn & `+15%` Gold |

### Sword Slot (`equipped_sword`)

| ID | Name | Cost | Visual / Attack FX | Gameplay Effect |
| :--- | :--- | :--- | :--- | :--- |
| `steel_broadsword` | **Steel Broadsword** | Free (Default) | Classic silver steel slash | Standard baseline stats |
| `elven_blade` | **Elven Blade** | `120` Gold | Emerald-silver rune edge | `+5%` Gold earned per quest |
| `sunfire_greatsword` | **Sunfire Greatsword** | `300` Gold | Blazing amber fire slash FX | `+10%` Gold earned per quest |
| `frostbite_claymore` | **Frostbite Claymore** | `450` Gold | Glacial ice crystal slash FX | `+15%` Gold earned per quest |
| `voidbreaker_blade` | **Voidbreaker Blade** | `750` Gold | Violet runic lightning slash FX | `+20%` Gold earned per quest |

### Pet Slot (`equipped_pet`)

| ID | Name | Cost | Companion Appearance | Passive Perk |
| :--- | :--- | :--- | :--- | :--- |
| `none` | **None** | Free (Default) | Solo adventurer | No companion passive |
| `ember_fox` | **Ember Fox** | `200` Gold | Flame-tailed crimson fox sprite | `+10%` Gold earned per quest |
| `crystal_owl` | **Crystal Owl** | `350` Gold | Glowing azure arcane owl | Hint unlocks `1` turn earlier |
| `baby_dragon` | **Baby Dragon** | `600` Gold | Winged emerald-gold wyrmling | `+15%` Gold earned per quest |
| `phoenix_chick` | **Phoenix Chick** | `900` Gold | Radiant solar-fire bird | `+1` extra turn on every quest |

> **Stacking Rules:** Additive stacking across equipped Armor, Sword, and Pet (for example, `Dragonbone Aegis` + `Phoenix Chick` = `+2` max turns; `Voidbreaker Blade` + `Dragonbone Aegis` + `Baby Dragon` = `+50%` Gold bonus).

### Consumable Battle Items (Usable Mid-Quest in `/play`)

| ID | Name | Cost | Effect During Active Quest | Limit |
| :--- | :--- | :--- | :--- | :--- |
| `elixir_reveal` | **Aegis Reveal Elixir** | `60` Gold | Immediately reveals the hidden secret category (`Person`, `Place`, or `Thing`) before the normal hint threshold | `1` per quest |
| `hourglass_time` | **Hourglass of Time** | `80` Gold | Grants `+3` extra turns (`max_questions += 3`) for the current battle | `1` per quest |
| `oracle_scroll` | **Oracle's Scroll** | `100` Gold | Grants an instant free AI hint without waiting for the turn threshold or spending a turn | `1` per quest |
| `midas_charm` | **Midas Charm** | `120` Gold | Grants `+50%` bonus Gold if the current quest ends in victory | `1` per quest |

---

## 5. PostgreSQL Database Design

`twenty/db.py` runs `twenty/schema.sql` automatically at FastAPI startup (`lifespan`) and via `python manage.py setup-db`. Schema upgrades use idempotent `CREATE TABLE IF NOT EXISTS` and `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` statements so existing databases migrate smoothly without destructive resets.

```mermaid
erDiagram
    USERS {
        uuid id PK
        citext handle UK
        varchar username
        bytea email_ciphertext
        bytea email_hash UK
        varchar password_hash
        integer gold "Phase 6 default 100"
        varchar equipped_armor "Phase 6 default iron_plate"
        varchar equipped_sword "Phase 6 default steel_broadsword"
        varchar equipped_pet "Phase 6 default none"
        timestamptz created_at
        timestamptz updated_at
    }
    USER_INVENTORY {
        uuid id PK "Phase 6"
        uuid user_id FK
        varchar item_id
        varchar category "armor sword pet consumable"
        integer quantity
        timestamptz acquired_at
    }
    SESSIONS {
        bytea token_hash PK
        uuid user_id FK
        timestamptz expires_at
        timestamptz revoked_at
    }
    PASSWORD_RESETS {
        uuid id PK
        uuid user_id FK
        varchar code_hash
        boolean verified
        integer attempts
        timestamptz expires_at
        timestamptz consumed_at
    }
    AUTH_LIMITS {
        varchar scope PK
        varchar key PK
        integer count
        timestamptz window_start
    }
    GAMES {
        uuid id PK
        uuid user_id FK
        varchar biome "Phase 6/7 default dungeon"
        varchar difficulty
        varchar enemy
        varchar secret
        varchar category
        boolean category_revealed "Phase 6 default false"
        jsonb history
        integer used
        integer max_questions "Phase 6 dynamic per difficulty + gear"
        boolean hinted
        varchar status "active won lost"
        integer score
        integer gold_earned "Phase 6 default 0"
        jsonb active_buffs "Phase 6 consumables used"
        integer last_closeness "legacy column"
        timestamptz created_at
        timestamptz updated_at
        timestamptz finished_at
    }

    USERS ||--o{ USER_INVENTORY : owns
    USERS ||--o{ SESSIONS : authenticates
    USERS ||--o{ PASSWORD_RESETS : recovers
    USERS ||--o{ GAMES : plays
```

### Privacy & Security Safeguards (`twenty/crypto.py`, `twenty/security.py`)
- **Encrypted Email PII:** Emails are encrypted at rest with **AES-256-GCM** (`email_ciphertext`) using `APP_ENCRYPTION_KEY`, paired with a keyed **HMAC-SHA256** blind index (`email_hash`) for constant-time unique lookup without storing plaintext emails.
- **Password Hashing:** `scrypt` (`N=2^14, r=8, p=1`) with per-password random 16-byte salt and constant-time verification.
- **Bearer Sessions:** Random 32-byte tokens stored strictly as SHA-256 digests (`sessions.token_hash`), revocable on logout or password change.
- **Rate Limiting:** PostgreSQL-backed `auth_limits` windows on registration, login, forgot-password requests, and OTP verification.

---

## 6. Detailed System Flows

### 6.1 Auth & 3-Step 6-Digit Password Reset Flow

```mermaid
sequenceDiagram
    actor Player
    participant UI as "Nuxt UI (/forgot-password)"
    participant API as "FastAPI (/auth/*)"
    participant Mail as "Mailer (SMTP / Dev Log)"
    participant DB as "PostgreSQL"

    Player->>UI: "1. Enter Handle or Email"
    UI->>API: "POST /auth/forgot-password"
    API->>DB: "Lookup user & store hashed 6-digit OTP"
    API->>Mail: "Send 6-digit code (10 min expiry)"
    API-->>UI: "200 OK (generic safe response)"

    Player->>UI: "2. Enter 6-digit OTP"
    UI->>API: "POST /auth/verify-reset-code"
    API->>DB: "Verify hash & increment attempts"
    API-->>UI: "verified: true"

    Player->>UI: "3. Submit new password"
    UI->>API: "POST /auth/reset-password"
    API->>DB: "Update scrypt hash, revoke all sessions"
    API-->>UI: "200 OK → Redirect to /login"
```

### 6.2 Unified Combat & LangGraph Turn Flow

```mermaid
flowchart TD
    START["Player submits message in Quest Log"] --> API["POST /games/{game_id}/ask"]
    API --> DIRECT{"is_direct_guess match?"}
    DIRECT -- "Exact Secret Match" --> WIN["Set status = won, compute Glory + Gold"]
    WIN --> FINISHER["Play projectile finisher + WinCelebration modal"]
    DIRECT -- "Question or Non-Match Guess" --> GRAPH["Invoke LangGraph Oracle Node"]
    GRAPH --> LLM["OracleAnswer (Yes/No/Sometimes + closeness + clue)"]
    LLM --> USED["Increment used turns & append to history"]
    USED --> CHECK{"used >= max_questions?"}
    CHECK -- "Yes" --> LOSS["Set status = lost, award consolation Gold"]
    CHECK -- "No" --> COUNTER["Play boss counter-attack animation & update Quest UI"]
```

### 6.3 Shop, Loadout & Consumable Item Flow (Phase 6 Planned)
1. **Buy (`POST /shop/buy`):** Begins a PostgreSQL transaction locking the user's row (`SELECT ... FOR UPDATE`), verifies `users.gold >= item.cost`, checks duplicate non-consumable ownership in `user_inventory`, deducts Gold, and inserts/increments the inventory row.
2. **Equip (`POST /inventory/equip`):** Confirms ownership in `user_inventory` (or default free item) and updates `users.equipped_armor`, `users.equipped_sword`, or `users.equipped_pet`.
3. **Use Item (`POST /games/{game_id}/use-item`):** Validates `status = 'active'`, ensures the consumable hasn't already been used on this quest (`active_buffs`), decrements `user_inventory.quantity`, and mutates the active battle state immediately (`category_revealed`, `max_questions`, `hinted`, or `midas_charm` buff).

### 6.4 Scoring & Medieval Rank Titles

**Glory Calculation (`twenty/game.py`):**
$$\text{Glory} = \text{round}\!\left(\max\!\left(10,\; \text{BaseScore} - \text{HintPenalty}\right) \times \text{DifficultyMultiplier}\right)$$

- Winning on an earlier turn retains a higher base score before multiplying by `1.0x` (`easy`), `1.5x` (`medium`), or `2.0x` (`hard`).
- **Hall of Champions Rank Titles (`frontend/app/utils/ranks.ts`):**

| Total Lifetime Glory | Rank Title |
| :--- | :--- |
| `5,000+` | **King** |
| `2,500 – 4,999` | **Arch Duke** |
| `1,000 – 2,499` | **Duke** |
| `500 – 999` | **General** |
| `200 – 499` | **Captain** |
| `0 – 199` | **Knight** |

---

## 7. Complete REST API Contract

### Live Endpoints (Implemented & Verified in Phases 0–5)

| Method & Path | Auth | Request / Behavior |
| :--- | :--- | :--- |
| `GET /health` | Public | Database & service health probe |
| `POST /auth/register` | Public | `{ handle, username, email, password }` → creates account + Bearer session |
| `POST /auth/login` | Public | `{ identifier, password }` → accepts In-Game ID or email |
| `POST /auth/logout` | Bearer | Revokes current session token |
| `POST /auth/forgot-password` | Public | `{ identifier }` → dispatches 6-digit OTP |
| `POST /auth/verify-reset-code` | Public | `{ identifier, code }` → verifies OTP without consuming |
| `POST /auth/reset-password` | Public | `{ identifier, code, new_password }` → updates password & revokes sessions |
| `POST /auth/cancel-reset` | Public | `{ identifier }` → cancels pending reset challenge |
| `GET /me` | Bearer | Returns profile (`handle`, `username`, `masked_email`, stats; Phase 6 adds `gold` & equipment) |
| `PATCH /me/username` | Bearer | `{ username }` → updates display username (`handle` remains immutable) |
| `POST /me/change-password` | Bearer | `{ current_password, new_password }` → rotates password & invalidates old tokens |
| `POST /games` | Bearer | `{ difficulty, biome? }` → starts new quest with AI secret & initial game state |
| `GET /games` | Bearer | Lists player's recent quests |
| `GET /games/latest` | Bearer | Fetches latest active or recent quest to resume cleanly |
| `GET /games/{game_id}` | Bearer | Fetches full state (`history`, `used`, `hint`, `status`, `score`, `enemy`) |
| `PATCH /games/{game_id}/difficulty` | Bearer | `{ difficulty, biome? }` → switches difficulty/boss before turn 1 completes |
| `POST /games/{game_id}/ask` | Bearer | `{ text }` → unified Yes/No question or instant-win direct guess |
| `POST /games/{game_id}/guess` | Bearer | `{ guess }` → explicit guess endpoint (kept for API/CLI parity) |
| `POST /games/{game_id}/hint` | Bearer | `{}` → unlocks category + clue once turn threshold is reached |
| `GET /leaderboard` | Public | Global Hall of Champions ranked by total lifetime Glory (`games.score`) |

### Planned Endpoints (Phase 6 & Phase 7)

| Method & Path | Phase | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET /shop` | Phase 6 | Bearer | Returns full `catalog.py` items, prices, effects, ownership flags, and user `gold` |
| `POST /shop/buy` | Phase 6 | Bearer | `{ item_id, quantity? }` → atomic Gold purchase into `user_inventory` |
| `GET /inventory` | Phase 6 | Bearer | Lists owned gear, consumable counts, and currently equipped loadout |
| `POST /inventory/equip` | Phase 6 | Bearer | `{ item_id }` → equips Armor, Sword, or Pet onto the user profile |
| `POST /games/{game_id}/use-item` | Phase 6 | Bearer | `{ item_id }` → consumes a Battle Item to apply an immediate buff to an active quest |
| `GET /map` | Phase 7 | Bearer | Returns the 7 realms (`biome`), unlock/victory counts, and 21 boss encounters |

---

## 8. Nuxt 4 Frontend Architecture

### Navigation & Route Structure
- **Current (Phase 5):** `/` directly mounts the 3-column Medieval Quest Arena, alongside `/leaderboard`, `/profile`, `/login`, `/register`, and `/forgot-password`.
- **Target RPG Flow (Phases 6–7):**
  - `/` **Home Hub (`index.vue`):** Player greeting, `HeroSprite` preview with equipped Armor/Sword/Pet, Glory Rank badge, Gold wallet pill, compact **"How to Play"** briefing, and primary **"Embark on Quest"** CTA (`/play`) plus quick links to `/shop`, `/inventory`, and `/map`.
  - `/play` **Quest Arena (`play.vue`):** Full-viewport 3-column layout without ugly outer page scrollbars:
    - **Left Column:** Difficulty selector, Quest Log (Category initially **`Unknown`**), Turn Crystal Meter, and Hint Scroll + **Consumable Belt** (Phase 6).
    - **Center Column:** `MedievalStage.vue` 2D indie arena displaying the biome backdrop, animated Hero + Pet sprite, animated Boss sprite (`Crypt Skeleton`, `Dark Shaman`, `Dungeon Guardian`, expanding to 21 bosses in Phase 7), projectile attacks, and boss counter-attacks.
    - **Right Column:** Clean custom-styled Adventure Log & unified Question/Guess command bar.
  - `/shop` **Merchant's Shop (`shop.vue`):** Filter tabs (`All`, `Armor`, `Swords`, `Pets`, `Battle Items`), live Gold wallet badge, item stat/preview cards, and instant equip option after purchase.
  - `/inventory` **Hero Armory (`inventory.vue`):** Live `HeroSprite` mannequin, active passive bonus summary, Armor/Sword/Pet slot equippers, and consumable pouch.
  - `/map` **World Map (`map.vue` — Phase 7):** Interactive 7-realm parchment map showing defeated bosses, realm difficulty picks, and direct launch into `/play?biome=<id>&difficulty=<tier>`.

---

## 9. Environment Variables

Copy `.env.example` to `.env` and configure the following keys (never commit `.env` or echo real values):

| Variable | Description |
| :--- | :--- |
| `GOOGLE_API_KEY` | Gemini API key (or LLM provider key matching `LLM_PROVIDER`) |
| `LLM_PROVIDER` / `LLM_MODEL` | LLM backend selector & model identifier |
| `DATABASE_URL` | PostgreSQL connection string (`postgresql://user:pass@host:port/dbname`) |
| `APP_ENCRYPTION_KEY` | Fernet / base64 32-byte secret generated via `python manage.py new-key` |
| `MAIL_MODE` / `SMTP_*` | `console` for local dev OTP output or `smtp` credentials for production mail |
| `NUXT_PUBLIC_API_BASE` | Backend base URL used by Nuxt (`http://127.0.0.1:8401` in local dev) |

---

## 10. Implementation Progress Tracker & Roadmap

### Completed & Verified (Phases 0–5)
- [x] **Phase 0–1 — Core Engine & CLI:** LangGraph workflow (`twenty/graph.py`), structured LLM oracle (`twenty/llm.py`), deterministic matching (`twenty/rules.py`), scoring (`twenty/game.py`), and terminal runner (`play.py`).
- [x] **Phase 2 — PostgreSQL & Encrypted Auth:** Schema DDL (`twenty/schema.sql`), `scrypt` + AES-256-GCM + HMAC blind indexes (`twenty/crypto.py`, `twenty/security.py`), session tokens, and 3-step 6-digit password recovery (`twenty/user_service.py`, `twenty/mailer.py`).
- [x] **Phase 3 — FastAPI Backend & Tests:** Full REST API (`twenty/api.py`), CORS configuration, lifespan schema initialization, and automated test suite (`pytest -q tests` — 16 passing tests covering engine & full-stack flows).
- [x] **Phase 4 — Nuxt 4 Frontend Shell:** Auth pages (`/login`, `/register`, `/forgot-password`), Hall of Champions (`/leaderboard`) with Medieval Rank Titles (`Knight` → `King`), and Hero Profile (`/profile`).
- [x] **Phase 5 — Medieval 2D Arena Redesign:** Full-screen 3-column layout, custom thin parchment/iron scrollbars, `Unknown` initial category mystery, instant-win direct guessing, correlation-scaled medieval projectile attacks, boss counter-attacks, and difficulty switching (`easy`, `medium`, `hard`).

### Milestone 1 — RPG Core Expansion (Phase 6 — Next)
- [ ] **Database & Gold Economy:** Extend `users` (`gold`, `equipped_armor`, `equipped_sword`, `equipped_pet`), `games` (`biome`, `category_revealed`, `max_questions`, `gold_earned`, `active_buffs`), and create `user_inventory` in `twenty/schema.sql`.
- [ ] **Catalog & Transactional Shop Service:** Implement `twenty/catalog.py` (5 Armors, 5 Swords, 5 Pet states, 4 Consumables) and `twenty/shop_service.py` with `FOR UPDATE` row locking and additive gear modifiers.
- [ ] **Updated Dungeon Bosses:** Replace legacy Dungeon bosses with `Crypt Skeleton` (Easy), `Dark Shaman` (Medium), and `Dungeon Guardian` (Hard) plus themed SVG sprites and attacks (`Bone Throw`, `Cursed Hex`, `Runic Slam`).
- [ ] **Shop, Inventory & Consumable Endpoints:** Expose `GET /shop`, `POST /shop/buy`, `GET /inventory`, `POST /inventory/equip`, and `POST /games/{game_id}/use-item`.
- [ ] **Frontend Home Hub, Arena Route & Armory:** Move Arena to `/play`, create `/` Home Hub with How-to-Play guide, add `/shop`, `/inventory`, `HeroSprite.vue`, and mid-battle Consumable Belt.
- [ ] **Verification:** Expand `tests/test_fullstack.py` for Gold, shop transactions, equip persistence, and consumable buffs; verify `pytest -q tests` and `npm run typecheck && npm run build`.

### Milestone 2 — 7-Realm World Map & 21 Bosses (Phase 7)
- [ ] **21-Boss Catalog & Realm Metadata:** Add `forest`, `lake`, `castle`, `snowy_field`, `desert`, and `tindirin` biomes with 3 bosses each to `twenty/catalog.py` and `twenty/rules.py`.
- [ ] **Interactive World Map (`/map`):** Build `GET /map` and `frontend/app/pages/map.vue` tracking cleared realms/bosses and launching themed quests into `/play?biome=<id>&difficulty=<tier>`.
- [ ] **7 Distinct Arena Backdrops & Boss Sprites:** Extend `MedievalStage.vue` and `attacks.ts` with custom realm backgrounds, ambient particles, and 21 unique boss sprites + attack animations.
- [ ] **Verification:** Test multi-biome quest creation, progression tracking, TypeScript typecheck, and Nuxt production build.
