"""CodeBuddy: entry point that connects all the modules.

The modules don't know about each other. Each panel posts messages
("a session finished", "a task was completed") and the app decides who reacts.
"""

from datetime import datetime

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding

from core.pet import Axolotl
from core.pomodoro import Phase, PomodoroTimer
from core.tasks import TaskManager
from services import google_sync
from services.audio import AudioManager
from services.monitor import SystemMonitor
from storage.json_storage import load_data, save_data
from ui.audio import AudioPanel
from ui.layout import MainLayout
from ui.pet import PetPanel
from ui.status_bar import StatusBar
from ui.tasks import TaskPanel
from ui.timer import TimerPanel

SETTINGS_FILE = "settings.json"


class CodeBuddyApp(App):
    TITLE = "CodeBuddy"
    CSS_PATH = "ui/style.tcss"
    ENABLE_COMMAND_PALETTE = False
    ALLOW_SELECT = False
    # Only keys that the layout and the panels don't already use.
    BINDINGS = [
        Binding("s", "toggle_timer", "Start/Pause"),
        Binding("r", "reset_timer", "Reset"),
        Binding("g", "sync_google", "Google"),
    ]

    def __init__(self):
        super().__init__()
        settings = load_data(SETTINGS_FILE, {})
        self.axolotl = Axolotl()  # loads its own saved state
        self.pomodoro = _make_timer(settings)
        self.audio = _make_audio(settings)
        self.task_manager = TaskManager()

        self.pet_panel = PetPanel(self.axolotl)
        self.timer_panel = TimerPanel(self.pomodoro)
        self.task_panel = TaskPanel(self.task_manager)
        self.audio_panel = AudioPanel(self.audio)
        self.status_bar = StatusBar(SystemMonitor())

    def compose(self) -> ComposeResult:
        # MainLayout adds the header and the footer itself.
        yield MainLayout(
            pet=self.pet_panel,
            timer=self.timer_panel,
            tasks=self.task_panel,
            audio=self.audio_panel,
            status_bar=self.status_bar,
        )

    def on_mount(self):
        # Save the pet regularly, so little is lost if the terminal is closed.
        self.set_interval(30, self.axolotl.save)

    def on_unmount(self):
        self.axolotl.save()
        self.audio.close()

    # Timer events: update the pet and play the alarm

    @on(TimerPanel.Started)
    def timer_started(self, event):
        self._follow_phase(event.phase)
        self.audio.play_alarm("session_start")

    @on(TimerPanel.Stopped)
    def timer_stopped(self):
        self.axolotl.go_idle()
        self.pet_panel.refresh_view()

    @on(TimerPanel.Finished)
    def session_finished(self, event):
        if event.finished is Phase.WORK:
            self.audio.play_alarm("work_done")
            self.notify("Great work! Time for a break.", title="Pomodoro")
        else:
            self.audio.play_alarm("break_done")
            self.notify("Break is over. Let's focus!", title="Pomodoro")
        self._follow_phase(event.next_phase)
        self.axolotl.save()

    def _follow_phase(self, phase):
        if phase is Phase.WORK:
            self.axolotl.start_studying()
        else:
            self.axolotl.rest()
        self.pet_panel.refresh_view()

        # Task and CPU events: update the pet

    @on(TaskPanel.Completed)
    def task_completed(self):
        self.axolotl.feed()
        self.pet_panel.refresh_view()
        self.axolotl.save()

    @on(StatusBar.CpuAlert)
    def cpu_changed(self, event):
        self.axolotl.set_stressed(event.is_high)
        self.pet_panel.refresh_view()

    # Settings

    @on(TimerPanel.DurationsChanged)
    @on(AudioPanel.SettingsChanged)
    def save_settings(self):
        save_data(
            SETTINGS_FILE,
            {
                "work_minutes": self.pomodoro.work_minutes,
                "break_minutes": self.pomodoro.break_minutes,
                "ambient_volume": self.audio.ambient_volume,
                "alarm_volume": self.audio.alarm_volume,
                "track": self.audio.track,
            },
        )

    # Google

    def action_sync_google(self):
        self.status_bar.show_sync("connecting")
        self._download_google()

    @work(thread=True, exclusive=True)
    def _download_google(self):
        # The network is slow, so this runs on another thread. The UI can only
        # be changed from the main thread, hence call_from_thread.
        try:
            tasks = google_sync.fetch_all()
        except google_sync.GoogleSyncError as error:
            self.call_from_thread(self.status_bar.show_sync, "error", str(error))
        else:
            self.call_from_thread(self._add_google_tasks, tasks)

    def _add_google_tasks(self, tasks):
        added = self.task_manager.merge_external(tasks)
        self.task_panel.refresh_view()
        when = datetime.now().strftime("%H:%M")
        self.status_bar.show_sync("done", f"Synced at {when} · {added} new task(s) added")

    # Keys

    def action_toggle_timer(self):
        self.timer_panel.toggle()

    def action_reset_timer(self):
        self.timer_panel.reset()


def _make_timer(settings):
    """Use the saved durations, or 25/5 if they are missing or invalid."""
    try:
        return PomodoroTimer(settings["work_minutes"], settings["break_minutes"])
    except (KeyError, TypeError, ValueError):
        return PomodoroTimer()


def _make_audio(settings):
    """Use the saved volumes and track, or the defaults."""
    keys = ("ambient_volume", "alarm_volume", "track")
    saved = {key: settings[key] for key in keys if key in settings}
    try:
        return AudioManager(**saved)
    except (TypeError, ValueError):
        return AudioManager()


if __name__ == "__main__":
    CodeBuddyApp().run()