# CodeBuddy

**CodeBuddy** is a gamified Python Terminal User Interface (TUI) productivity companion built with [Textual](https://textual.textualize.io/) and [Rich](https://github.com/Textualize/rich). Inspired by Tamagotchi virtual pets and the Pomodoro technique, it places an animated pixel-art axolotl inside your terminal that swims around its tank, drops friendly reminders during long coding sessions, and reacts live to your focus timers, completed tasks, and CPU load.

---

## Features

- **Animated Pixel-Art Axolotl Companion:** Rendered natively in the terminal using 24-bit RGB Unicode half-blocks (`▀`, `▄`, `█`) built from a single modular pixel template across 6 animated states (*Idle*, *Studying*, *Eating*, *Happy*, *Sleeping*, and *High-CPU Stressed*), complete with autonomous 2D tank swimming, custom pet naming, gradually decaying *Happy* & *Food* meters, and 75+ rotating coding/hydration/posture reminders.
- **Pomodoro Focus Timer:** Configurable focus and break intervals measured accurately with `time.monotonic()`, complete with session tracking and synthesized bell chimes.
- **Interactive To-Do List:** Add, edit, complete, and delete local tasks with optional `YYYY-MM-DD` dates and `HH:MM` deadline times. Completing a task feeds the axolotl a strawberry (with anti-spam `rewarded` protection).
- **Synthesized Ambient Music & Alarms:** 8 zero-static melodic background loops (*Lofi*, *Lounge*, *Piano*, *Dream*, *Bossa*, *Cafe*, *Harp*, *Synth*) generated mathematically in pure Python and played via `pygame.mixer` on separate channels from alarm chimes.
- **Live CPU Telemetry:** Polls CPU usage via `psutil` without blocking input, triggering a stressed reaction when sustained CPU load exceeds 80%.
- **Google Tasks & Calendar Sync (Optional):** Read-only OAuth2 import (`credentials.json` / `token.json`) running on a background worker thread with `external_id` deduplication and full offline fallback.
- **Customizable & Responsive Workspace:** Toggle individual panels (`1`–`4`), enter full-screen **Pet-Only Zen Mode (`0`)**, or dock CodeBuddy in a narrow split terminal pane beside your editor (`.narrow` responsive stacking).

---

## Installation & Quick Start

Requires **Python 3.10+** and a modern terminal with UTF-8 & truecolor support (Windows Terminal, VS Code integrated terminal, iTerm2, or GNOME Terminal).

### Windows (PowerShell)

```powershell
git clone https://github.com/alexia355/code-buddy.git
cd code-buddy
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

### macOS / Linux

```bash
git clone https://github.com/alexia355/code-buddy.git
cd code-buddy
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Tip: Launch Anytime With a 1-Word `codebuddy` Alias

If you keep CodeBuddy docked in a VS Code split terminal while coding, you can add a one-word `codebuddy` shortcut so you don't have to `cd` into the folder every time:

- **Windows PowerShell** — run `notepad $PROFILE` and add:
  ```powershell
  function codebuddy { & "C:\path\to\code-buddy\.venv\Scripts\python.exe" "C:\path\to\code-buddy\app.py" }
  ```
- **macOS / Linux (`~/.bashrc` or `~/.zshrc`)**:
  ```bash
  alias codebuddy="/path/to/code-buddy/.venv/bin/python /path/to/code-buddy/app.py"
  ```

---

## Keyboard Shortcuts

| Key | Action |
| :---: | :--- |
| `s` / `r` | Start or pause Pomodoro timer / Reset timer |
| `Space` | Check or uncheck the highlighted task (feeds your axolotl!) |
| `n` / `e` / `d` | Create new task / Edit task / Delete task |
| `p` | Pet your axolotl (triggers happy hearts & a fresh message) |
| `g` | Import tasks & upcoming events from Google Tasks & Calendar |
| `1` / `2` / `3` / `4` | Show or hide **Pomodoro** / **Tasks** / **Sound** / **Status** |
| `0` | Toggle **Pet-Only Zen Mode** (full-screen aquarium) |
| `q` | Save state and quit |

---

## Optional Google Tasks & Calendar Setup

Core features work **100% offline**. To enable Google sync (`g`):

1. In the [Google Cloud Console](https://console.cloud.google.com/), create a project and enable the **Google Tasks API** and **Google Calendar API**.
2. Configure an OAuth consent screen and create an **OAuth 2.0 Client ID** of type **Desktop app**.
3. Download the JSON file and save it as:
   - Windows: `C:\Users\<you>\.codebuddy\credentials.json`
   - macOS / Linux: `~/.codebuddy/credentials.json`
4. Press `g` inside CodeBuddy to sign in once in your browser. A `token.json` refresh token is saved locally in `~/.codebuddy/` for future launches.

---

## Project Architecture

CodeBuddy uses a **modular event-driven architecture** where domain logic (`core/`) has zero UI dependencies, local files live safely in `~/.codebuddy/` via atomic `.tmp` writes and `.bak` recovery, and `ui/` panels communicate exclusively by posting Textual messages handled in `app.py`:

```text
code-buddy/
├── app.py                   # Entry point wiring panel events (@on) to domain logic
├── core/
│   ├── pet.py               # Axolotl state machine, stat decay, quips & pixel frame builder
│   ├── pomodoro.py          # UI-independent Pomodoro countdown & phase transitions
│   └── tasks.py             # @dataclass Task model, validation & TaskManager CRUD
├── ui/
│   ├── layout.py            # Responsive MainLayout, TopBar & panel/Zen toggles
│   ├── style.tcss           # Pink-and-teal Textual stylesheet & .narrow responsive rules
│   ├── pet.py               # Half-block RGB renderer, 2D tank roaming & RenameScreen
│   ├── timer.py             # TimerPanel & DurationScreen modal
│   ├── tasks.py             # Scrollable TaskPanel & TaskScreen date/time modal
│   ├── audio.py             # Aligned 4-button Music & Alarm volume controls
│   └── status_bar.py        # Split CPU load meter & Google Sync status indicator
├── services/
│   ├── audio.py             # Procedural melodic WAV synthesis & dual-channel pygame mixer
│   ├── monitor.py           # Sustained high-CPU detection via psutil
│   └── google_sync.py       # Read-only OAuth2 Google Tasks & Calendar importer
├── storage/
│   └── json_storage.py      # Atomic UTF-8 JSON load/save with .bak corruption backup
└── tests/                   # Automated pytest unit test suite (isolated temp data_dir)
```

---

## Running the Tests

All unit tests run isolated inside a temporary folder (`tmp_path`) so your real `~/.codebuddy/` data is never modified:

```powershell
python -m pytest -v
```

---

## Authors

- **Chirica Bianca Nicoleta** (323CA)
- **Mitrache Alexia** (323CA)
