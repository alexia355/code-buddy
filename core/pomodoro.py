"""Pomodoro timer logic, independent of the user interface."""

from enum import Enum


class Phase(Enum):
    WORK = "work"
    BREAK = "break"


class PomodoroTimer:
    """Counts down and alternates between work sessions and breaks.

    The class does not measure time itself: the UI calls `tick(elapsed)`
    with the seconds that passed, so the tests do not wait 25 minutes.
    """

    MIN_MINUTES = 1
    MAX_MINUTES = 180

    def __init__(self, work_minutes=25, break_minutes=5):
        self.work_minutes = self._check_minutes(work_minutes)
        self.break_minutes = self._check_minutes(break_minutes)
        self.phase = Phase.WORK
        self.is_running = False
        self.completed_sessions = 0
        self.remaining = float(self.phase_duration)

    @classmethod
    def _check_minutes(cls, value):
        minutes = int(value)
        if not cls.MIN_MINUTES <= minutes <= cls.MAX_MINUTES:
            raise ValueError(
                f"Duration must be between {cls.MIN_MINUTES} and {cls.MAX_MINUTES} minutes"
            )
        return minutes

    @property
    def phase_duration(self):
        """Total length of the current phase, in seconds."""
        if self.phase is Phase.WORK:
            return self.work_minutes * 60
        return self.break_minutes * 60

    @property
    def progress(self):
        """How much of the current phase has passed, from 0 to 1."""
        return 1 - self.remaining / self.phase_duration

    @property
    def is_fresh(self):
        """True , if the current phase has not started yet."""
        return self.remaining == self.phase_duration

    def start(self):
        self.is_running = True

    def pause(self):
        self.is_running = False

    def reset(self):
        """Stop the timer and go back to the start of a work session."""
        self.is_running = False
        self.phase = Phase.WORK
        self.remaining = float(self.phase_duration)

    def configure(self, work_minutes, break_minutes):
        """Change durations. Both are checked before anything changes."""
        work = self._check_minutes(work_minutes)
        pause = self._check_minutes(break_minutes)
        self.work_minutes = work
        self.break_minutes = pause
        self.reset()

    def tick(self, elapsed=1.0):
        """Subtract the elapsed time. Return the finished phase or None."""
        if not self.is_running:
            return None
        self.remaining = max(0.0, self.remaining - elapsed)
        if self.remaining > 0:
            return None

        finished = self.phase
        if finished is Phase.WORK:
            self.completed_sessions += 1
            self.phase = Phase.BREAK
        else:
            self.phase = Phase.WORK
        self.remaining = float(self.phase_duration)
        return finished

    def format_remaining(self):
        """Remaining time as text, e.g. 24:59."""
        # Round up, so 00:00 only shows when the session has really ended.
        seconds = int(-(-self.remaining // 1))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"