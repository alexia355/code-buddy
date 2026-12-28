"""Tests for the audio manager, using a simulated sound card."""

import pytest

from services.audio import AMBIENT_SOUNDS, AudioManager


@pytest.fixture
def audio(data_dir, monkeypatch):
    """An AudioManager with a fake audio device, closed after each test."""
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")  # simulated sound card
    manager = AudioManager()
    yield manager
    manager.close()


def test_play_and_pause(audio):
    """The ambient sound toggles, and an alarm does not stop it."""
    assert audio.available
    assert audio.toggle_ambient() is True
    audio.play_alarm("work_done")  # the alarm does not stop the ambient sound
    assert audio.is_playing
    assert audio.toggle_ambient() is False


def test_volumes_are_independent_and_limited(audio):
    """Each volume changes on its own and stays between 0 and 1."""
    audio.change_ambient_volume(5)
    audio.change_alarm_volume(-5)
    assert audio.ambient_volume == 1.0
    assert audio.alarm_volume == 0.0


def test_tracks_rotate(audio):
    """Next goes through every ambient sound and back to the first."""
    first = audio.track
    seen = [first]
    for _ in range(len(AMBIENT_SOUNDS) - 1):
        track = audio.next_track()
        assert track not in seen
        seen.append(track)
    assert audio.next_track() == first


def test_methods_are_safe_after_close(audio):
    """After close(), methods do nothing instead of crashing."""
    audio.close()
    audio.play_alarm("work_done")
    assert audio.toggle_ambient() is False