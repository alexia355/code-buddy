"""Tests for app.py: the whole app runs headless and the modules react to each other."""

import asyncio

import pytest

from app import CodeBuddyApp
from core.pet import Mood
from core.pomodoro import Phase
from core.tasks import Task
from services import google_sync
from storage.json_storage import load_data


@pytest.fixture
def run(data_dir, monkeypatch):
    """Start the full app in test mode, with a fake sound card and temporary data."""
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")

    def run_scenario(scenario):
        async def start():
            app = CodeBuddyApp()
            async with app.run_test(size=(120, 40)) as pilot:
                await scenario(app, pilot)

        asyncio.run(start())

    return run_scenario


def test_timer_keys_change_the_pet(run):
    """s starts the timer and the pet studies; r resets it and the pet goes idle."""

    async def scenario(app, pilot):
        await pilot.press("s")
        await pilot.pause()
        assert app.pomodoro.is_running
        assert app.axolotl.mood is Mood.STUDYING
        await pilot.press("r")
        await pilot.pause()
        assert not app.pomodoro.is_running
        assert app.axolotl.mood is Mood.IDLE

    run(scenario)


def test_finished_session_puts_the_pet_to_sleep(run):
    """When a work session ends, the break starts and the pet rests."""

    async def scenario(app, pilot):
        await pilot.press("s")
        # Skip almost the whole session instead of waiting 25 minutes.
        app.pomodoro.remaining = 0.01
        await pilot.pause(0.6)
        assert app.pomodoro.phase is Phase.BREAK
        assert app.axolotl.mood is Mood.SLEEPING

    run(scenario)


def test_completed_task_feeds_the_pet(run):
    """Ticking a task in the task panel makes the pet eat."""

    async def scenario(app, pilot):
        app.task_manager.add("Write tests")
        app.task_panel.refresh_view()
        await pilot.pause()
        app.task_panel.action_toggle()
        await pilot.pause()
        assert app.axolotl.mood is Mood.EATING

    run(scenario)


def test_high_cpu_stresses_the_pet(run):
    """Two high CPU readings in a row make the pet stressed."""

    async def scenario(app, pilot):
        app.status_bar.monitor._read_cpu = lambda: 99.0
        app.status_bar.poll()
        app.status_bar.poll()
        await pilot.pause()
        assert app.axolotl.mood is Mood.STRESSED

    run(scenario)


def test_new_durations_are_saved(run):
    """Changing the timer durations writes them to settings.json."""

    async def scenario(app, pilot):
        app.pomodoro.configure(50, 10)
        app.save_settings()
        settings = load_data("settings.json", {})
        assert (settings["work_minutes"], settings["break_minutes"]) == (50, 10)

    run(scenario)


def test_google_sync_offline_and_online(run, monkeypatch):
    """Without credentials the app shows a message; with Google data, tasks are added."""

    async def scenario(app, pilot):
        await pilot.press("g")
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert "credentials.json" in app.status_bar.info

        remote = [Task("From Google", source="google tasks", external_id="tasks:1")]
        monkeypatch.setattr(google_sync, "fetch_all", lambda: remote)
        await pilot.press("g")
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert "From Google" in [task.title for task in app.task_manager.tasks]
        assert "1 new" in app.status_bar.info

    run(scenario)