# CodeBuddy

CodeBuddy is a terminal productivity app with an animated ASCII axolotl. It combines a Pomodoro timer, a to-do list and ambient sounds, and the axolotl reacts to what you do: it studies while you focus, sleeps during breaks, eats when you finish a task and gets stressed when the CPU is busy.

Made by Alexia Mitrache and Bianca Nicoleta Chirica (323CA) for the DPP course.

## Features

- Animated axolotl with moods: idle, studying, sleeping, eating, stressed
- Pomodoro timer with configurable work and break durations
- To-do list with due dates, saved locally in JSON
- Ambient sounds (rain, waves) and alarms, generated in code
- Live CPU monitor in the status bar
- Optional import from Google Tasks and Google Calendar (read-only)

## Requirements

- Python 3.10 to 3.13
- A terminal with UTF-8 support (Windows Terminal, GNOME Terminal, iTerm2), at least 90 columns wide for the two-column layout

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
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

## Keys

| Key | Action |
|---|---|
| `s` | Start / pause the timer |
| `r` | Reset the timer |
| `g` | Import from Google |
| `n` / `e` / `d` | New / edit / delete task (in the task list) |
| `space` | Mark the selected task as done |
| `1` `2` `3` `4` | Show or hide the timer, tasks, sound and CPU panels |
| `0` | Zen mode |
| `p` `t` `l` `m` | Focus the pet, timer, task list or sound panel |
| `q` | Quit |

The buttons also work with the mouse.

## Google Tasks and Calendar (optional)

1. Create a project in [Google Cloud Console](https://console.cloud.google.com) and enable the **Google Tasks API** and **Google Calendar API**.
2. Set up the OAuth consent screen as **External** and add your Google account under **Test users**.
3. Create an OAuth client of type **Desktop app** and download the JSON file.
4. Save it as `credentials.json` in the `.codebuddy` folder in your home directory (`~/.codebuddy/` on Linux, `C:\Users\<you>\.codebuddy\` on Windows).
5. Press `g` in the app. The browser opens once to sign in.

The import is read-only: it brings open tasks and calendar events from the next 7 days. Never commit `credentials.json` or `token.json`.

## Data

Everything is saved in the `.codebuddy` folder in your home directory: tasks, the axolotl's state, settings and the generated sounds.

## Project structure

| Folder | Contents |
|---|---|
| `core/` | Logic: Pomodoro timer, axolotl, tasks |
| `ui/` | Textual panels, layout and styles |
| `services/` | Audio, CPU monitor, Google sync |
| `storage/` | JSON saving and loading |
| `tests/` | pytest tests |
| `app.py` | Entry point that connects the modules |

## Tests

```bash
python -m pytest
```
