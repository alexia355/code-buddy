"""Main screen layout: arranges the panels and adapts to narrow terminals."""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Grid, Vertical
from textual.events import Resize
from textual.widget import Widget
from textual.widgets import Footer, Header, Static


def _placeholder(panel_id: str, title: str, classes: str = "panel") -> Static:
    """Fallback box used when a panel has not been passed in yet."""
    box = Static(f"{title} area", id=panel_id, classes=classes)
    box.border_title = title
    return box


class MainLayout(Vertical):
    """Places the panels on screen without depending on their inner logic."""

    NARROW_WIDTH = 90

    BINDINGS = [
        Binding("p", "focus_zone('pet-panel')", "Pet"),
        Binding("t", "focus_zone('timer-panel')", "Timer"),
        Binding("l", "focus_zone('tasks-panel')", "Tasks"),
        Binding("m", "focus_zone('audio-panel')", "Audio"),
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
            else _placeholder("status-bar", "System", classes="status-bar")
        )

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Grid(id="columns"):
            with Vertical(id="left-column", classes="column"):
                yield self.pet
                yield self.audio
            with Vertical(id="right-column", classes="column"):
                yield self.timer
                yield self.tasks
        yield self.status_bar
        yield Footer()

    def on_resize(self, event: Resize) -> None:
        """Stack the columns vertically when the terminal becomes too narrow."""
        self.set_class(event.size.width < self.NARROW_WIDTH, "narrow")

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
