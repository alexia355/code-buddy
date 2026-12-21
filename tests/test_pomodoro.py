"""Tests for the Pomodoro timer logic."""

import pytest

from core.pomodoro import Phase, PomodoroTimer


def test_does_not_count_while_stopped():
    """Time passes only after start()."""
    timer = PomodoroTimer(1, 1)
    assert timer.tick(10) is None
    assert timer.remaining == 60


def test_work_is_followed_by_break_and_work_again():
    """Phases alternate and only work sessions are counted."""
    timer = PomodoroTimer(1, 2)
    timer.start()
    assert timer.tick(59) is None
    # The last second ends the work session and starts the break.
    assert timer.tick(1) is Phase.WORK
    assert timer.phase is Phase.BREAK
    assert timer.remaining == 120
    assert timer.completed_sessions == 1
    assert timer.tick(120) is Phase.BREAK
    assert timer.phase is Phase.WORK
    assert timer.completed_sessions == 1


def test_pause_keeps_remaining_time():
    """Ticks while paused do not change the remaining time."""
    timer = PomodoroTimer(1, 1)
    timer.start()
    timer.tick(20)
    timer.pause()
    timer.tick(20)
    assert timer.remaining == 40


def test_reset_returns_to_full_work_session():
    """Reset stops the timer and starts a fresh work session."""
    timer = PomodoroTimer(1, 1)
    timer.start()
    timer.tick(60)
    timer.reset()
    assert (timer.phase, timer.remaining, timer.is_running) == (Phase.WORK, 60, False)


@pytest.mark.parametrize("minutes", [0, -5, 181, "abc", ""])
def test_invalid_durations_change_nothing(minutes):
    """A bad value is rejected and the old durations are kept."""
    timer = PomodoroTimer(25, 5)
    with pytest.raises(ValueError):
        timer.configure(10, minutes)
    # The valid work value must not be applied on its own.
    assert (timer.work_minutes, timer.break_minutes) == (25, 5)


def test_time_is_formatted_as_minutes_and_seconds():
    """Remaining time is shown as MM:SS, rounded up."""
    timer = PomodoroTimer(25, 5)
    assert timer.format_remaining() == "25:00"
    timer.start()
    # Half a second has passed, but the display still shows a full minute.
    timer.tick(0.5)
    assert timer.format_remaining() == "25:00"
    timer.tick(1)
    assert timer.format_remaining() == "24:59"