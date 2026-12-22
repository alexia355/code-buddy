"""Pomodoro panel: clock, buttons and the window for setting durations."""

from time import monotonic

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Button, Digits, Input, Label, ProgressBar

from core.pomodoro import Phase, PomodoroTimer


class TimerPanel(Vertical):
    """Draws the timer and tells the app when something happens."""

    class Started(Message):
        """The timer started or resumed after a pause."""

        def __init__(self, phase):
            super().__init__()
            self.phase = phase

    class Stopped(Message):
        """The timer was paused or reset."""

    class Finished(Message):
        """A session ended and the next one started automatically."""

        def __init__(self, finished, next_phase):
            super().__init__()
            self.finished = finished
            self.next_phase = next_phase

    class DurationsChanged(Message):
        """The user picked new durations."""

    def __init__(self, pomodoro: PomodoroTimer):
        super().__init__(id="timer-panel", classes="panel")
        self.pomodoro = pomodoro
        self._last_tick = monotonic()

    def compose(self) -> ComposeResult:
        yield Label(id="phase")
        yield Digits(id="clock")
        yield ProgressBar(total=1, show_eta=False, show_percentage=False, id="progress")
        with Horizontal(classes="buttons"):
            yield Button("Start", id="toggle", variant="success", compact=True)
            yield Button("Reset", id="reset", compact=True)
            yield Button("Set time", id="durations", compact=True)

    def on_mount(self):
        self.border_title = "Pomodoro"
        # Called 4 times a second without blocking the keyboard.
        self.set_interval(0.25, self._on_tick)
        self.refresh_view()

    def _on_tick(self):
        # Measure real elapsed time, so the timer stays correct even if the app lags.
        now = monotonic()
        elapsed = now - self._last_tick
        self._last_tick = now
        if not self.pomodoro.is_running:
            return
        finished = self.pomodoro.tick(elapsed)
        if finished is not None:
            self.post_message(self.Finished(finished, self.pomodoro.phase))
        self.refresh_view()

    def refresh_view(self):
        """Update every part of the panel from the timer's current state."""
        timer = self.pomodoro
        name = "Focus" if timer.phase is Phase.WORK else "Break"
        self.query_one("#phase", Label).update(
            f"{name}  |  sessions done: {timer.completed_sessions}"
        )
        self.query_one("#clock", Digits).update(timer.format_remaining())
        self.query_one("#progress", ProgressBar).update(progress=timer.progress)
        button = self.query_one("#toggle", Button)
        if timer.is_running:
            button.label = "Pause"
        else:
            button.label = "Start" if timer.is_fresh else "Resume"

    @on(Button.Pressed, "#toggle")
    def toggle(self):
        if self.pomodoro.is_running:
            self.pomodoro.pause()
            self.post_message(self.Stopped())
        else:
            # Restart the clock, so time spent paused is not counted.
            self._last_tick = monotonic()
            self.pomodoro.start()
            self.post_message(self.Started(self.pomodoro.phase))
        self.refresh_view()

    @on(Button.Pressed, "#reset")
    def reset(self):
        self.pomodoro.reset()
        self.post_message(self.Stopped())
        self.refresh_view()

    @on(Button.Pressed, "#durations")
    def ask_durations(self):
        screen = DurationScreen(self.pomodoro.work_minutes, self.pomodoro.break_minutes)
        # The second argument is called with the result when the window closes.
        self.app.push_screen(screen, self._apply_durations)

    def _apply_durations(self, values):
        if values is None:  # the window was closed with Escape
            return
        self.pomodoro.configure(*values)
        self.post_message(self.Stopped())
        self.post_message(self.DurationsChanged())
        self.refresh_view()


class DurationScreen(ModalScreen):
    """Window for choosing the work and break minutes."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, work_minutes, break_minutes):
        super().__init__()
        self._work = work_minutes
        self._break = break_minutes

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label("Focus minutes")
            yield Input(str(self._work), type="integer", id="work")
            yield Label("Break minutes")
            yield Input(str(self._break), type="integer", id="break")
            yield Label("", id="error")
            yield Label("Enter = save    Esc = cancel", classes="hint")

    @on(Input.Submitted)
    def save(self):
        work = self.query_one("#work", Input).value
        pause = self.query_one("#break", Input).value
        try:
            # The constructor checks the limits, so the rule lives in one place.
            PomodoroTimer(work, pause)
        except ValueError:
            self.query_one("#error", Label).update("Use whole minutes from 1 to 180")
            return
        self.dismiss((int(work), int(pause)))

    def action_cancel(self):
        self.dismiss(None)