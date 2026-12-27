"""Controls for the background music and the alarm volume."""

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Button, Label

from services.audio import AudioManager


class AudioPanel(Vertical):
    """Two aligned 4-button rows: music controls and alarm controls.

    Both rows share identical column widths so every button and volume % lines up:
        ♪ Music  Lofi    [Play] [Next]   Vol [−]  40% [+]
        ♫ Alarm  Chime   [Test] [Mute]   Vol [−]  80% [+]
    """

    class SettingsChanged(Message):
        """A volume or the track changed, so the settings should be saved."""

    STEP = 0.1

    def __init__(self, audio: AudioManager):
        super().__init__(id="audio-panel", classes="panel")
        self.audio = audio
        self._saved_alarm_volume = audio.alarm_volume or 0.8

    def compose(self) -> ComposeResult:
        with Horizontal(classes="sound-row"):
            yield Label("♪ Music", classes="sound-name")
            yield Label(id="track-name", classes="sound-detail")
            yield Button("Play", id="play", classes="sound-action", compact=True)
            yield Button("Next", id="next", classes="sound-action", compact=True)
            yield Label("Vol", classes="sound-vol-label")
            yield Button("−", id="ambient-down", classes="sound-step", compact=True)
            yield Label(id="ambient-volume", classes="sound-percent")
            yield Button("+", id="ambient-up", classes="sound-step", compact=True)
        with Horizontal(classes="sound-row"):
            yield Label("♫ Alarm", classes="sound-name")
            yield Label("Chime", classes="sound-detail")
            yield Button("Test", id="test", classes="sound-action", compact=True)
            yield Button("Mute", id="alarm-mute", classes="sound-action", compact=True)
            yield Label("Vol", classes="sound-vol-label")
            yield Button("−", id="alarm-down", classes="sound-step", compact=True)
            yield Label(id="alarm-volume", classes="sound-percent")
            yield Button("+", id="alarm-up", classes="sound-step", compact=True)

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
        self.query_one("#track-name", Label).update(audio.track.capitalize())
        self.query_one("#ambient-volume", Label).update(f"{audio.ambient_volume:.0%}")
        self.query_one("#alarm-volume", Label).update(f"{audio.alarm_volume:.0%}")
        self.query_one("#play", Button).label = "Pause" if audio.is_playing else "Play"
        self.query_one("#alarm-mute", Button).label = (
            "Unmute" if audio.alarm_volume == 0 else "Mute"
        )

    @on(Button.Pressed, "#play")
    def toggle(self):
        self.audio.toggle_ambient()
        self.refresh_view()

    @on(Button.Pressed, "#test")
    def test_alarm(self):
        self.audio.play_alarm("work_done")

    @on(Button.Pressed, "#alarm-mute")
    def toggle_alarm_mute(self):
        if self.audio.alarm_volume > 0:
            self._saved_alarm_volume = self.audio.alarm_volume
            self.audio.change_alarm_volume(-1.0)
        else:
            restore = self._saved_alarm_volume if self._saved_alarm_volume > 0 else 0.8
            self.audio.change_alarm_volume(restore)
        self._changed()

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
