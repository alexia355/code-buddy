"""Main screen layout: arranges the panels and adapts to narrow terminals."""

from datetime import datetime

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Grid, Horizontal, Vertical
from textual.events import Resize
from textual.widget import Widget
from textual.widgets import Footer, Label, Static


class TopBar(Horizontal):
    """Cozy custom top bar replacing Textual's plain default Header."""

    def __init__(self):
        super().__init__(id="top-bar")

    def compose(self) -> ComposeResult:
        yield Label(" ♡ CodeBuddy ", id="brand-title")
        yield Label("terminal companion", id="brand-subtitle")
        yield Label("", id="top-clock")

    def on_mount(self) -> None:
        self.set_interval(1.0, self._update_clock)
        self._update_clock()

    def _update_clock(self) -> None:
        now = datetime.now().strftime("%H:%M")
        self.query_one("#top-clock", Label).update(f"✦  {now}")


def _placeholder(panel_id: str, title: str, classes: str = "panel") -> Static:
    """Fallback box used when a panel has not been passed in yet."""
    box = Static(f"{title} area", id=panel_id, classes=classes)
    box.border_title = title
    return box


class MainLayout(Vertical):
    """Places the panels on screen without depending on their inner logic."""

    NARROW_WIDTH = 90

    BINDINGS = [
        Binding("1", "toggle_panel('timer')", "Timer"),
        Binding("2", "toggle_panel('tasks')", "Tasks"),
        Binding("3", "toggle_panel('audio')", "Sound"),
        Binding("4", "toggle_panel('status')", "Status"),
        Binding("0", "toggle_zen", "Zen"),
        Binding("p", "focus_zone('pet-panel')", "Pet", show=False),
        Binding("t", "focus_zone('timer-panel')", "Timer", show=False),
        Binding("l", "focus_zone('tasks-panel')", "Tasks", show=False),
        Binding("m", "focus_zone('audio-panel')", "Audio", show=False),
        Binding("q", "app.quit", "Quit"),
    ]

    def __init__(
        self,
        pet: Widget | None = None,
        timer: Widget | None = None,
        tasks: Widget | None = None,
        audio: Widget | None = None,
        status_bar: Widget | None = None,
    ):
        super().__init__(id="main-layout")
        self.pet = pet if pet is not None else _placeholder("pet-panel", "Axolotl")
        self.timer = timer if timer is not None else _placeholder("timer-panel", "Pomodoro")
        self.tasks = tasks if tasks is not None else _placeholder("tasks-panel", "Tasks")
        self.audio = audio if audio is not None else _placeholder("audio-panel", "Audio")
        self.status_bar = (
            status_bar
            if status_bar is not None
            else _placeholder("status-bar", "CPU", classes="panel status-bar")
        )

    def compose(self) -> ComposeResult:
        yield TopBar()
        with Grid(id="columns"):
            with Vertical(id="left-column", classes="column"):
                yield self.pet
            with Vertical(id="right-column", classes="column"):
                yield self.timer
                yield self.audio
                yield self.tasks
                yield self.status_bar
        yield Footer(show_command_palette=False)

    def on_resize(self, event: Resize) -> None:
        """Stack the columns vertically when the terminal becomes too narrow."""
        self.set_class(event.size.width < self.NARROW_WIDTH, "narrow")

    def _sync_columns(self) -> None:
        """Hide the right column and expand the pet when all right-side panels are hidden."""
        right_visible = (
            self.timer.display
            or self.audio.display
            or self.status_bar.display
            or self.tasks.display
        )
        self.query_one("#right-column", Vertical).display = right_visible
        self.set_class(not right_visible, "single-column")

    def action_toggle_panel(self, name: str) -> None:
        """Show or hide an optional panel (timer, tasks, audio, or status)."""
        panels = {
            "timer": self.timer,
            "tasks": self.tasks,
            "audio": self.audio,
            "status": self.status_bar,
        }
        panel = panels.get(name)
        if panel is None:
            return
        panel.display = not panel.display
        self._sync_columns()

    def action_toggle_zen(self) -> None:
        """Toggle Pet-only mode (hide right-side panels, or bring them all back)."""
        optional = (self.timer, self.tasks, self.audio, self.status_bar)
        show_all = not any(panel.display for panel in optional)
        for panel in optional:
            panel.display = show_all
        self._sync_columns()

    def action_focus_zone(self, panel_id: str) -> None:
        """Move keyboard focus to a panel or its first interactive control."""
        matches = self.query(f"#{panel_id}")
        if not matches:
            return
        panel = matches.first()
        if panel.can_focus:
            panel.focus()
            return
        for child in panel.query("*"):
            if child.can_focus:
                child.focus()
                return
