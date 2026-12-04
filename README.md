# Chronicles of Tindirin

**Chronicles of Tindirin** is a dark-fantasy pixel-art Twenty Questions RPG powered by LangGraph and OpenAI. Venture across **7 realms** and face **21 unique bosses** by asking Yes/No questions, triggering mid-battle consumables, unlocking clues, and naming the sealed secret before your turn crystals shatter to earn Gold, Glory, ranks, and gear.

---

## Download & Play (No Coding Setup Required)

Download the installer for your computer from the [**GitHub Releases page**](https://github.com/munifhaikal/The-Chronicles-of-Tindirin-/releases/latest):

- **Windows 10 / 11 (64-bit):** [`ChroniclesOfTindirin-Setup-1.0.1.exe`](https://github.com/munifhaikal/The-Chronicles-of-Tindirin-/releases/download/v1.0.1/ChroniclesOfTindirin-Setup-1.0.1.exe)
- **Linux (64-bit Ubuntu 22.04+ / Debian 12+):** [`ChroniclesOfTindirin-1.0.1.AppImage`](https://github.com/munifhaikal/The-Chronicles-of-Tindirin-/releases/download/v1.0.1/ChroniclesOfTindirin-1.0.1.AppImage)

> **Running straight from a cloned folder?** Double-click `run_game.bat` on Windows (or run `./run_game.sh` on Linux/macOS) — it creates `.venv`, installs dependencies, builds the frontend if needed, initializes the SQLite database, and opens the game automatically.

### Windows Install Steps
1. Download `ChroniclesOfTindirin-Setup-<version>.exe` from the Releases page.
2. Double-click the installer. Because the student build is not code-signed, Windows SmartScreen may show *"Windows protected your PC"* — click **More info**, then **Run anyway**.
3. Follow the installer wizard (creates a Start Menu shortcut and Desktop shortcut).
4. Open **Chronicles of Tindirin** — a local console window opens the server on `127.0.0.1` and launches the game in your browser. Close the launcher window when you finish playing.

### Linux Install Steps
1. Download `ChroniclesOfTindirin-<version>.AppImage`.
2. Make it executable (`chmod +x ChroniclesOfTindirin-*.AppImage`) and double-click (or run `./ChroniclesOfTindirin-*.AppImage`).

### Run from Downloaded ZIP or Cloned Folder (`run_game.bat` / `run_game.sh`)
If you downloaded the repository via **Code -> Download ZIP** (or `git clone`) instead of the Release installer above, make sure **Python 3.12+** and **Node.js 20+** are installed, then:
- **Windows:** Unzip the folder and double-click **`run_game.bat`**.
- **Linux / macOS:** Unzip the folder, run `chmod +x run_game.sh`, and run **`./run_game.sh`**.

Both scripts run 4 automatic steps for you:
1. Switch into the project folder cleanly.
2. *(First run only)* Create `.venv` and install Python packages from `requirements.txt`.
3. *(First run only)* Install frontend packages and build the static UI (`frontend/.output/public`).
4. Initialize the local SQLite database via `launcher.py`, start FastAPI on `127.0.0.1`, and open the game in your browser. Every launch after the first starts in ~2 seconds.

### First-Run Setup (Your Own OpenAI API Key)
1. The very first time you open the game, a **Setup Pop-up** appears before the login screen.
2. Paste your personal **OpenAI API key** (get one at https://platform.openai.com/api-keys) and click **Test key**.
   - Once the test succeeds, click **Save & Play** (your key is saved privately on your machine and never sent back to the browser unmasked).
3. *(Optional)* Add an email address and **app password** (Gmail / Outlook / Yahoo) if you want **Forgot password** emails enabled, or click **Skip email** to play immediately without email recovery.
4. Create an account and start playing!

---

## How to Play & Game Rules
- **Goal:** Guess the hidden secret before your turn crystals run out (**20 turns** Easy, **15 turns** Medium, **12 turns** Hard).
- **Ask & Strike (`/play`):** Type a Yes/No question (e.g., *"Can it fly?"* or *"Does it use electricity?"*). Useful clues launch your pixel hero finishers; off-mark questions trigger boss counter-attacks.
- **Direct Guess:** Type the answer directly at any time (e.g., *"elephant"* or *"is it a bike?"*). Naming it right away breaks the seal immediately.
- **Oracle Hint:** After enough turns (`10` base, reduced by equipped Swords), summon a single-use **Arcane Hint** (reveals the secret's `Category` and gives a clue).
- **7 Realms (`/map`):** Choose from **Dungeon**, **Whispering Forest**, **Moonlit Lake**, **Obsidian Castle**, **Snowy Field**, **Sunscorched Desert**, and **Tindirin**, each with Easy, Medium, and Hard bosses.
- **Shop & Armory (`/shop`, `/inventory`):** Spend Gold earned from quests on **Armor**, **Swords**, **Companion Pets**, and single-use **Consumables** (`Aegis Reveal Elixir`, `Hourglass of Time`, `Oracle's Scroll`, `Midas Charm`).

---

## OpenAI Key & Cost Note
Because you enter your **own** OpenAI API key, OpenAI bills your account directly per game played (defaulting to `gpt-4o-mini` in Setup/Settings, or whichever model you choose under Advanced). In our 20-game automated benchmark with `gpt-6-luna` (`$0.10 / 1M` input tokens, `$0.50 / 1M` output tokens), the measured cost averaged **`$0.00097` per 20-turn game** (under `$0.10` for 100 full games), with a `1.26s` median response time (`1.82s` average). See [submission/cost_report.md](submission/cost_report.md) and [submission/estimate.md](submission/estimate.md) for the full dataset.

---

## Where Your Data Lives & Uninstalling
- **Windows:** `%APPDATA%\ChroniclesOfTindirin\` (`settings.json` and embedded `twenty_questions.db`)
- **Linux:** `~/.config/chronicles-of-tindirin/` (`settings.json` and `twenty_questions.db`)
- **Updating:** Installing a newer version preserves your saved accounts and settings.
- **Uninstalling (Windows):** Use Windows *Add or remove programs*; the uninstaller asks whether to remove your saved data folder (default **No**).

---

## Troubleshooting
- **The browser did not open automatically:** Copy the `http://127.0.0.1:<port>` address printed in the launcher window into your browser.
- **"Port in use" error:** The launcher automatically falls back to another free local port on `127.0.0.1`.
- **My OpenAI key was rejected or ran out of credit:** Open **Spartan Profile (top-right) -> Settings** and test/save a new API key.
- **Password reset says it is off:** Email setup was skipped on first run. Open **Settings**, enter your email + app password, click **Test email**, and save.
