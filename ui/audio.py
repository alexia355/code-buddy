"""Controls for the ambient sound and the alarm volume."""

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Button, Label

from services.audio import AudioManager


class AudioPanel(Vertical):
    """Buttons for playing the ambient sound and changing both volumes."""

    class SettingsChanged(Message):
        """A volume or the track changed, so the settings should be saved."""

    STEP = 0.1

    def __init__(self, audio: AudioManager):
        super().__init__(id="audio-panel", classes="panel")
        self.audio = audio

    def compose(self) -> ComposeResult:
        with Horizontal(classes="buttons"):
            yield Label(id="ambient-info")
            yield Button("Play", id="play", compact=True)
            yield Button("Next", id="next", compact=True)
            yield Button(" - ", id="ambient-down", compact=True)
            yield Button(" + ", id="ambient-up", compact=True)
        with Horizontal(classes="buttons"):
            yield Label(id="alarm-info")
            yield Button("Test", id="test", compact=True)
            yield Button(" - ", id="alarm-down", compact=True)
            yield Button(" + ", id="alarm-up", compact=True)

    def on_mount(self):
        self.border_title = "Sound"
        # Without a sound card, show it and disable every button.
        if not self.audio.available:
            self.border_title = "Sound (no audio device)"
            for button in self.query(Button):
                button.disabled = True
        self.refresh_view()

    def refresh_view(self):
        audio = self.audio
        self.query_one("#ambient-info", Label).update(
            f"{audio.track.capitalize():6}{audio.ambient_volume:4.0%}"
        )
        self.query_one("#alarm-info", Label).update(f"Alarm {audio.alarm_volume:4.0%}")
        self.query_one("#play", Button).label = "Pause" if audio.is_playing else "Play"

    @on(Button.Pressed, "#play")
    def toggle(self):
        self.audio.toggle_ambient()
        self.refresh_view()

    @on(Button.Pressed, "#test")
    def test_alarm(self):
        self.audio.play_alarm("work_done")

    @on(Button.Pressed, "#next")
    def next_track(self):
        self.audio.next_track()
        self._changed()

    @on(Button.Pressed, "#ambient-down")
    def ambient_down(self):
        self.audio.change_ambient_volume(-self.STEP)
        self._changed()

    @on(Button.Pressed, "#ambient-up")
    def ambient_up(self):
        self.audio.change_ambient_volume(self.STEP)
        self._changed()

    @on(Button.Pressed, "#alarm-down")
    def alarm_down(self):
        self.audio.change_alarm_volume(-self.STEP)
        self._changed()

    @on(Button.Pressed, "#alarm-up")
    def alarm_up(self):
        self.audio.change_alarm_volume(self.STEP)
        self._changed()

    def _changed(self):
        self.refresh_view()
        self.post_message(self.SettingsChanged())