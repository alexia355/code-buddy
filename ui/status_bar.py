"""Bottom bar: CPU load and the latest message."""

from rich.text import Text
from textual.message import Message
from textual.widgets import Static

from services.monitor import SystemMonitor


class StatusBar(Static):
    """Polls the CPU and tells the app when the load gets high or drops again."""

    class CpuAlert(Message):
        """The CPU load crossed the threshold, in either direction."""

        def __init__(self, is_high):
            super().__init__()
            self.is_high = is_high

    BAR_WIDTH = 10

    def __init__(self, monitor: SystemMonitor):
        super().__init__(id="status-bar")
        self.monitor = monitor
        self.info = "Ready"

    def on_mount(self):
        # Read the CPU every 1.5 seconds without blocking the app.
        self.set_interval(1.5, self.poll)
        self.refresh_view()

    def poll(self):
        # Send the alert only when the state changes, not on every reading.
        if self.monitor.update():
            self.post_message(self.CpuAlert(self.monitor.is_high))
        self.refresh_view()

    def show_info(self, message):
        """Show a short message next to the CPU bar."""
        self.info = message
        self.refresh_view()

    def refresh_view(self):
        """Redraw the bar, for example: CPU ███░░░░░░░  30%  |  Ready"""
        percent = self.monitor.percent
        filled = round(percent / 100 * self.BAR_WIDTH)
        bar = "█" * filled + "░" * (self.BAR_WIDTH - filled)
        line = Text(" CPU ")
        line.append(bar, style="red" if self.monitor.is_high else "green")
        line.append(f" {percent:3.0f}%  |  {self.info}")
        self.update(line)