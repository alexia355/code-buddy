"""Bottom row: a small CPU meter and a clear Google sync status box."""

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.message import Message
from textual.widgets import Static

from services.monitor import SystemMonitor
from storage import json_storage


class StatusBar(Horizontal):
    """Polls the CPU and shows what Google sync is doing, in plain words."""

    class CpuAlert(Message):
        """The CPU load crossed the threshold, in either direction."""

        def __init__(self, is_high):
            super().__init__()
            self.is_high = is_high

    BAR_WIDTH = 5

    def __init__(self, monitor: SystemMonitor):
        super().__init__(id="status-bar")
        self.monitor = monitor
        self.sync_state = "idle"
        self.sync_message = ""

    def compose(self) -> ComposeResult:
        yield Static(id="cpu-box", classes="panel")
        yield Static(id="sync-box", classes="panel")

    def on_mount(self):
        self.query_one("#cpu-box", Static).border_title = "CPU"
        self.query_one("#sync-box", Static).border_title = "Google sync"
        # Read the CPU every 1.5 seconds without blocking the app.
        self.set_interval(1.5, self.poll)
        self.refresh_view()

    def poll(self):
        # Send the alert only when the state changes, not on every reading.
        if self.monitor.update():
            self.post_message(self.CpuAlert(self.monitor.is_high))
        self.refresh_cpu()

    @property
    def info(self) -> str:
        """Latest status or Google sync message (used by app integration tests)."""
        return self.sync_message

    def show_sync(self, state, message=""):
        """Update the Google box. state: idle, connecting, done or error."""
        self.sync_state = state
        self.sync_message = message
        self.refresh_sync()

    def show_info(self, message):
        """Kept for compatibility: show a plain message in the Google box."""
        self.show_sync("info", message)

    def refresh_view(self):
        self.refresh_cpu()
        self.refresh_sync()

    def refresh_cpu(self):
        """Compact 5-square meter matching Happy/Food: ■■□□□ 31%."""
        percent = self.monitor.percent
        filled = round(percent / 100 * self.BAR_WIDTH)
        color = "#f38ba8" if self.monitor.is_high else "#2dd4bf"
        line = Text()
        line.append("■" * filled, style=color)
        line.append("□" * (self.BAR_WIDTH - filled), style="#585b70")
        line.append(f" {percent:3.0f}%", style="bold #fff0f5")
        self.query_one("#cpu-box", Static).update(line)

    def refresh_sync(self):
        line = Text()
        state = self.sync_state
        if state == "connecting":
            line.append("◌ ", style="bold #f9e2af")
            line.append("Signing in via browser…", style="#fff0f5")
        elif state == "done":
            line.append("✓ ", style="bold #2dd4bf")
            line.append(self.sync_message, style="#fff0f5")
        elif state == "error":
            line.append("✗ ", style="bold #f38ba8")
            line.append(self.sync_message, style="#fff0f5")
        elif state == "info":
            line.append(self.sync_message, style="#fff0f5")
        elif _is_signed_in():
            line.append("● ", style="bold #2dd4bf")
            line.append("Signed in · press ", style="#fff0f5")
            line.append("g", style="bold #f5a9b8")
            line.append(" to sync Tasks & Calendar", style="#fff0f5")
        else:
            line.append("○ ", style="#c8b6c2")
            line.append("Offline · press ", style="#c8b6c2")
            line.append("g", style="bold #f5a9b8")
            line.append(" to sync Tasks & Calendar", style="#c8b6c2")
        self.query_one("#sync-box", Static).update(line)


def _is_signed_in():
    """True if a Google login token was saved by an earlier sync."""
    return (json_storage.DATA_DIR / "token.json").exists()
