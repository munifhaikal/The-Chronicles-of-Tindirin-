# Developing Chronicles of Tindirin

Developer guide for cloning, running from source, initializing the database, running tests, generating the cost/latency report, and building desktop installers.

---

## 1. Prerequisites
- **Python 3.12+** (with `venv` / `pip`)
- **Node.js 22 LTS** (Node 20+ supported)
- **Git**
- *(Optional)* **Docker / PostgreSQL** if you prefer testing against Postgres instead of the default embedded SQLite database.

---

## 2. Getting the Code
- **Collaborators:** Accept the repository invite, then clone:
  ```powershell
  git clone <repo-url>
  cd <repo-folder>
  ```
- **External contributors:** Fork the repository on GitHub, clone your fork, work on a `feature/<name>` branch, and open a pull request.

---

## 3. Running from Source

### A. Configure `.env` (Never Commit `.env`)
```powershell
# Windows PowerShell
Copy-Item .env.example .env
```
```bash
# Linux / macOS
cp .env.example .env
```
Set your own `OPENAI_API_KEY=` and `OPENAI_MODEL=gpt-4o-mini` in `.env` (or leave `.env` unconfigured to test the first-run Setup Modal in the browser).

### B. Install Backend & Initialize Database
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_db.py
```
On Linux:
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python setup_db.py
```
`setup_db.py` creates the embedded SQLite database (`twenty_questions.db`) and auto-generates `PRIVACY_KEY` in the per-user data directory. To use PostgreSQL instead, set `DB_BACKEND=postgres` (or `DATABASE_URL`) in `.env` and pass `--postgres` (plus `--admin-user` if needed).

### C. Build Static Frontend & Run Unified Server (Recommended)
```powershell
cd frontend
npm install
npm run generate
cd ..
.\.venv\Scripts\python.exe launcher.py
```
Open `http://127.0.0.1:8401`.

### D. Optional Two-Terminal Hot-Reload Mode (Nuxt Dev + FastAPI)
- **Terminal 1 (Backend):**
  ```powershell
  .\.venv\Scripts\python.exe -m twenty.api
  ```
- **Terminal 2 (Frontend):**
  ```powershell
  cd frontend
  npm run dev
  ```
Open `http://localhost:3000`. Note: after adding new files inside `frontend/public/`, restart `npm run dev` so Nitro picks them up.

---

## 4. Tests & Typechecks
Tests use deterministic fake/mocked LLM replies (zero OpenAI cost):
```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
cd frontend
npm run typecheck
```
Before committing or pushing, always verify no secrets are tracked:
```powershell
git ls-files | Select-String -Pattern '(^|/)\.env$'
git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"
```
Both commands must print nothing.

---

## 5. Cost & Latency Report (`submission/`)
With `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_PRICE_INPUT_PER_M`, and `OPENAI_PRICE_OUTPUT_PER_M` set in `.env`:
```powershell
.\.venv\Scripts\python.exe -m twenty.report --runs 20 --yes
```
Copy the generated `reports/cost_report_*.md` and `reports/cost_report_*.csv` files to `submission/cost_report.md` and `submission/cost_report.csv`, and fill in `submission/estimate.md`.

---

## 6. Building Installers (`installer/`)
- **Windows:** Requires **Inno Setup 6** (`iscc`). Run:
  ```powershell
  .\installer\build_windows.ps1 -Version 1.0.0
  ```
  Outputs `installer/Output/ChroniclesOfTindirin-Setup-1.0.0.exe`.
- **Linux (Ubuntu 22.04+):** Requires `appimagetool` and `libfuse2`. Run:
  ```bash
  chmod +x installer/build_linux.sh
  ./installer/build_linux.sh 1.0.0
  ```
  Outputs `installer/Output/ChroniclesOfTindirin-1.0.0.AppImage`.
- **Automated Releases:** Pushing a `v*` git tag (e.g., `git tag v1.0.0 && git push origin v1.0.0`) runs [.github/workflows/release.yml](.github/workflows/release.yml) to build and upload both installers to GitHub Releases.

---

## 7. Project Map
| Area | Files |
|---|---|
| Secrets, rules, 7 realms & 21 bosses | `twenty/rules.py`, `twenty/catalog.py` |
| LangGraph game flow & host prompts | `twenty/graph.py`, `twenty/models.py` |
| OpenAI client, retries & metering | `twenty/llm.py`, `twenty/meter.py`, `twenty/report.py` |
| Dual SQLite / PostgreSQL layer | `twenty/db.py`, `twenty/schema_sqlite.sql`, `twenty/schema.sql`, `setup_db.py` |
| Accounts, shop & RPG game state | `twenty/user_service.py`, `twenty/shop_service.py`, `twenty/game.py` |
| FastAPI server & SPA static mount | `twenty/api.py`, `launcher.py`, `twenty/settings.py` |
| Pixel sprites, stage, UI & audio | `frontend/app/pages/`, `frontend/app/components/`, `frontend/app/stores/`, `frontend/app/composables/` |
