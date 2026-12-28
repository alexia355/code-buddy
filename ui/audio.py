"""Controls for background music and alarm volume as two single-line side-by-side cards."""

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.message import Message
from textual.widgets import Button, Label

from services.audio import AudioManager


class AudioPanel(Horizontal):
    """Two compact side-by-side single-line cards: Music (left) and Alarm (right)."""

    class SettingsChanged(Message):
        """A volume or the track changed, so the settings should be saved."""

    STEP = 0.1

    def __init__(self, audio: AudioManager):
        super().__init__(id="audio-panel")
        self.audio = audio
        self._saved_alarm_volume = audio.alarm_volume or 0.8

    def compose(self) -> ComposeResult:
        with Horizontal(id="music-card", classes="panel sound-card"):
            yield Button("Play", id="play", classes="sound-action", compact=True)
            yield Button("Next", id="next", classes="sound-action", compact=True)
            yield Button("−", id="ambient-down", classes="sound-step sound-vol-start", compact=True)
            yield Label(id="ambient-volume", classes="sound-percent")
            yield Button("+", id="ambient-up", classes="sound-step", compact=True)

        with Horizontal(id="alarm-card", classes="panel sound-card"):
            yield Button("Test", id="test", classes="sound-action", compact=True)
            yield Button("Mute", id="alarm-mute", classes="sound-action", compact=True)
            yield Button("−", id="alarm-down", classes="sound-step sound-vol-start", compact=True)
            yield Label(id="alarm-volume", classes="sound-percent")
            yield Button("+", id="alarm-up", classes="sound-step", compact=True)

    def on_mount(self):
        if not self.audio.available:
            for button in self.query(Button):
                button.disabled = True
        self.refresh_view()

    def refresh_view(self):
        audio = self.audio
        music_card = self.query_one("#music-card", Horizontal)
        alarm_card = self.query_one("#alarm-card", Horizontal)

        if audio.available:
            music_card.border_title = f"Music · {audio.track.capitalize()}"
            alarm_card.border_title = "Alarm"
        else:
            music_card.border_title = "Music (no audio)"
            alarm_card.border_title = "Alarm (no audio)"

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
