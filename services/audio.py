"""Alarms and ambient sounds, played with pygame.mixer.

The sounds are generated in code on first launch, so no downloaded files
or licenses are needed.
"""

import math
import os
import random
import wave
from array import array

# Must be set before the import, otherwise pygame prints a banner.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

try:
    import pygame
except ImportError:  # the app still works without sound
    pygame = None

from storage import json_storage

SAMPLE_RATE = 22050
AMBIENT_SOUNDS = ["rain", "waves"]


class AudioManager:
    """Plays the alarm and the ambient sound on separate channels and volumes."""

    AMBIENT_CHANNEL = 0
    ALARM_CHANNEL = 1

    def __init__(self, ambient_volume=0.4, alarm_volume=0.8, track="rain"):
        self.ambient_volume = _clamp(ambient_volume)
        self.alarm_volume = _clamp(alarm_volume)
        self.track = track if track in AMBIENT_SOUNDS else AMBIENT_SOUNDS[0]
        self.is_playing = False
        self.available = False
        self._sounds = {}
        if pygame is None:
            return
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1)
            self._load_sounds()
            self.available = True
        except (pygame.error, OSError):
            # No sound card: every method stays safe to call.
            self.available = False

    def _load_sounds(self):
        """Generate each sound once, save it as .wav and load it."""
        folder = json_storage.DATA_DIR / "sounds"
        folder.mkdir(parents=True, exist_ok=True)
        generators = {
            "work_done": lambda: _chime([523, 659, 784]),
            "break_done": lambda: _chime([784, 659, 523]),
            "session_start": lambda: _chime([659]),
            "rain": _rain,
            "waves": _waves,
        }
        for name, generate in generators.items():
            path = folder / f"{name}.wav"
            if not path.exists():
                _write_wav(path, generate())
            self._sounds[name] = pygame.mixer.Sound(str(path))

    def play_alarm(self, name):
        """Play a short signal. The ambient sound keeps playing on its channel."""
        if not self.available:
            return
        channel = pygame.mixer.Channel(self.ALARM_CHANNEL)
        channel.set_volume(self.alarm_volume)
        channel.play(self._sounds[name])

    def toggle_ambient(self):
        """Start or pause the ambient sound. Return the new state."""
        if not self.available:
            return False
        channel = pygame.mixer.Channel(self.AMBIENT_CHANNEL)
        if self.is_playing:
            channel.pause()
        elif channel.get_busy():
            channel.unpause()
        else:
            channel.play(self._sounds[self.track], loops=-1)
            channel.set_volume(self.ambient_volume)
        self.is_playing = not self.is_playing
        return self.is_playing

    def next_track(self):
        """Switch to the next ambient sound and return its name."""
        position = AMBIENT_SOUNDS.index(self.track)
        self.track = AMBIENT_SOUNDS[(position + 1) % len(AMBIENT_SOUNDS)]
        if self.available:
            channel = pygame.mixer.Channel(self.AMBIENT_CHANNEL)
            channel.stop()
            if self.is_playing:
                channel.play(self._sounds[self.track], loops=-1)
                channel.set_volume(self.ambient_volume)
        return self.track

    def change_ambient_volume(self, step):
        self.ambient_volume = _clamp(self.ambient_volume + step)
        if self.available:
            pygame.mixer.Channel(self.AMBIENT_CHANNEL).set_volume(self.ambient_volume)

    def change_alarm_volume(self, step):
        self.alarm_volume = _clamp(self.alarm_volume + step)
        if self.available:
            pygame.mixer.Channel(self.ALARM_CHANNEL).set_volume(self.alarm_volume)

    def close(self):
        """Stop all sound and release the audio device when the app exits."""
        if self.available:
            pygame.mixer.stop()
            pygame.mixer.quit()
        self.available = False
        self.is_playing = False


def _clamp(volume):
    """Keep the volume between 0 and 1, without values like 0.30000000000000004."""
    return round(min(1.0, max(0.0, float(volume))), 2)


def _write_wav(path, samples):
    """Write samples between -1 and 1 to a mono 16-bit WAV file."""
    data = array("h", (int(max(-1.0, min(1.0, s)) * 32767) for s in samples))
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes(data.tobytes())


def _chime(notes):
    """One fading bell tone for each frequency, one after another."""
    samples = []
    length = int(SAMPLE_RATE * 0.35)
    for frequency in notes:
        for i in range(length):
            t = i / SAMPLE_RATE
            fade = math.exp(-6 * t) * min(1.0, i / 100)
            samples.append(0.6 * fade * math.sin(2 * math.pi * frequency * t))
    return samples


def _smooth_noise(seconds, smoothing):
    """Filtered noise: the higher `smoothing` is, the deeper it sounds."""
    samples = []
    value = 0.0
    for _ in range(int(SAMPLE_RATE * seconds)):
        value = smoothing * value + (1 - smoothing) * random.uniform(-1, 1)
        samples.append(value)
    return samples


def _make_loop(samples, overlap):
    """Blend the end into the start, so the repeat has no audible click."""
    body = samples[:-overlap]
    tail = samples[-overlap:]
    for i in range(overlap):
        weight = i / overlap
        body[i] = body[i] * weight + tail[i] * (1 - weight)
    return body


def _rain():
    return _make_loop([s * 0.9 for s in _smooth_noise(9, 0.6)], SAMPLE_RATE)


def _waves():
    noise = _make_loop(_smooth_noise(13, 0.93), SAMPLE_RATE)
    total = len(noise)
    # The volume rises and falls twice per loop, like two waves.
    return [
        s * 2.5 * (0.55 - 0.45 * math.cos(4 * math.pi * i / total))
        for i, s in enumerate(noise)
    ]