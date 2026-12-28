# CodeBuddy

**GitHub:** https://github.com/alexia355/code-buddy

CodeBuddy is a terminal productivity app built with [Textual](https://textual.textualize.io/) and [Rich](https://github.com/Textualize/rich), featuring an animated pixel-art axolotl companion. It combines a Pomodoro timer, a to-do list, live CPU monitoring, and calming background music — and the axolotl reacts live to what you do: it studies while you focus, sleeps during breaks, eats a strawberry when you finish a task, celebrates when you pet it, and gets stressed when the CPU stays busy.

Made by **Alexia Mitrache** and **Bianca Nicoleta Chirica** (323CA) for the DPP course.

## Features

- **Animated pixel-art axolotl:** Rendered in 24-bit RGB Unicode half-blocks (`▀`, `▄`, `█`) with 6 animated moods (*idle*, *studying*, *sleeping*, *eating*, *happy*, *stressed*), autonomous 2D tank roaming, custom pet naming, gradually decaying *Happy* and *Food* bars, and rotating coding/break reminders
- **Pomodoro timer:** Configurable work and break durations with session tracking and bell chimes
- **Interactive to-do list:** Add, edit, complete, and delete tasks with optional `YYYY-MM-DD` dates and `HH:MM` deadline times, saved locally in JSON (completing a task feeds the axolotl once via `rewarded` protection)
- **Calming background music & alarms:** 8 synthesized melodic loops (*Lofi*, *Lounge*, *Piano*, *Dream*, *Bossa*, *Cafe*, *Harp*, *Synth*) and alarm chimes generated in code, with independent channels and volume controls
- **Live CPU monitor & Google sync bar:** Compact 5-square CPU meter alongside clear Google sync status
- **Optional Google Tasks & Calendar sync:** Read-only OAuth2 import on a background thread with `external_id` deduplication and full offline fallback
- **Customizable & responsive layout:** Toggle panels (`1`–`4`), switch to full-screen Pet-Only Zen mode (`0`), or dock in a narrow split terminal pane (`.narrow` responsive stacking)

## Requirements

- Python 3.10 to 3.13
- A modern terminal with UTF-8 and truecolor support (Windows Terminal, VS Code integrated terminal, GNOME Terminal, iTerm2), at least 90 columns wide for the two-column layout

## Technologies

- **Python 3.10+**
- **Textual** and **Rich**: terminal user interface, layout, widgets and animations
- **pygame.mixer**: alarms and ambient music, synthesized in code
- **psutil**: live CPU monitoring
- **google-api-python-client** and **google-auth-oauthlib**: OAuth2 and read-only Google Tasks / Calendar import
- **json**: local persistence
- **pytest**: unit and integration tests
- **Git and GitHub**: one branch per member, pull requests into `main`
- **Paradigms**: object-oriented design for the domain classes (`Axolotl`, `PomodoroTimer`, `Task`) and event-driven programming with Textual messages, so the interface stays responsive

## Installation

Linux / macOS:

```bash
git clone https://github.com/alexia355/code-buddy.git
cd code-buddy
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Windows (PowerShell):

```powershell
git clone https://github.com/alexia355/code-buddy.git
cd code-buddy
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### Tip: Launch Anytime With a `codebuddy` Alias

If you like keeping CodeBuddy open in a split terminal pane while coding, you can create a one-word `codebuddy` shortcut:

- **Windows PowerShell** — run `notepad $PROFILE` and add:
  ```powershell
  function codebuddy { & "C:\path\to\code-buddy\.venv\Scripts\python.exe" "C:\path\to\code-buddy\app.py" }
  ```
- **Linux / macOS (`~/.bashrc` or `~/.zshrc`)**:
  ```bash
  alias codebuddy="/path/to/code-buddy/.venv/bin/python /path/to/code-buddy/app.py"
  ```

## Keys

| Key | Action |
|---|---|
| `s` | Start / pause the timer |
| `r` | Reset the timer |
| `g` | Import from Google Tasks & Calendar |
| `n` / `e` / `d` | New / edit / delete task (in the task list) |
| `space` | Mark the selected task as done (feeds the axolotl) |
| `1` `2` `3` `4` | Show or hide the Timer, Tasks, Sound, and Status panels |
| `0` | Pet-only Zen mode |
| `p` `t` `l` `m` | Focus the Pet, Timer, Task list, or Sound panel |
| `q` | Save and quit |

All buttons also work with the mouse.

## Google Tasks and Calendar (optional)

Core features work **100% offline**. To enable Google sync:

1. Create a project in [Google Cloud Console](https://console.cloud.google.com) and enable the **Google Tasks API** and **Google Calendar API**.
2. Set up the OAuth consent screen as **External** and add your Google account under **Test users**.
3. Create an OAuth client of type **Desktop app** and download the JSON file.
4. Save it as `credentials.json` in the `.codebuddy` folder in your home directory (`~/.codebuddy/` on Linux/macOS, `C:\Users\<you>\.codebuddy\` on Windows).
5. Press `g` in the app. The browser opens once to sign in and saves `token.json` locally.

The import is read-only: it brings open tasks and calendar events from the next 7 days. Never commit `credentials.json` or `token.json`.

## Data

Everything is saved in the `.codebuddy` folder in your home directory: tasks, the axolotl's state, settings, and the generated sounds.

## Project structure

| Folder | Contents |
|---|---|
| `core/` | Domain logic: Pomodoro timer, axolotl companion, tasks |
| `ui/` | Textual panels, responsive layout, and pink-and-teal styles |
| `services/` | Melodic audio synthesis, CPU monitor, Google OAuth2 sync |
| `storage/` | Atomic JSON saving and loading with `.bak` recovery |
| `tests/` | `pytest` unit and integration tests |
| `app.py` | Entry point that connects all modules via events |

## Contributions

**Alexia Mitrache**
- JSON storage with backups for corrupted files and safe writes (`storage/`)
- Pomodoro timer: logic and Textual panel with a duration dialog (`core/pomodoro.py`, `ui/timer.py`)
- CPU monitor and status bar logic (`services/monitor.py`, `ui/status_bar.py`)
- Audio manager with separate alarm and ambient channels and volumes (`services/audio.py`, `ui/audio.py`)
- Google Tasks and Calendar sync with OAuth2 (`services/google_sync.py`)
- `app.py`, which connects all the modules through messages
- Tests for storage, Pomodoro, CPU, audio, Google sync and the whole app
- First version of the README, `requirements.txt` and the project setup

**Bianca Nicoleta Chirica**
- Main screen layout: responsive narrow mode, toggleable panels, zen mode, key bindings and custom top bar (`ui/layout.py`)
- Pink and teal Textual theme (`ui/style.tcss`)
- Axolotl companion: moods, stats that decay over time, reminders and quips, petting reaction, renaming and saving (`core/pet.py`)
- Pixel-art axolotl rendered with half-blocks, thought bubble and 2D roaming in its tank (`ui/pet.py`)
- To-do list: `Task` validation with dates and HH:MM times, `TaskManager` with reward protection and Google deduplication, task panel and add/edit dialog (`core/tasks.py`, `ui/tasks.py`)
- 8 melodic background music loops and the redesign of the sound cards and the CPU / Google bar
- Tests for the axolotl and tasks, extended README and the `codebuddy` alias guide, testing on Windows

## Challenges

- **Textual's event loop.** Animations, the timer and CPU polling had to run without freezing the keyboard. We used `set_interval` instead of loops with `sleep`, and a background worker with `call_from_thread` for the slow Google requests.
- **Keeping modules independent.** Panels post messages (`Started`, `Finished`, `Completed`, `CpuAlert`) and only `app.py` decides who reacts, so each of us could build and test a module on her own branch.
- **Google OAuth2 setup.** Google Cloud required 2-step verification, the consent screen needed test users, and the Calendar API had to be enabled separately. A clear `GoogleSyncError` keeps the app working offline when anything goes wrong.
- **Matching our modules.** Google tasks had to fit the `Task` class (an empty string instead of `None` for no date, a default for blank titles); tests caught these mismatches early.
- **Working on Linux and Windows.** We pinned the dependencies in `requirements.txt`, kept user data in `~/.codebuddy` instead of the repo, and tested on both systems.

## Tests

```bash
python -m pytest -v
```
