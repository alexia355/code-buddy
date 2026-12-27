"""Alarms and calming background music, played with pygame.mixer.

All tracks are synthesized cleanly in code on first launch using soft electric-piano,
vibraphone, and celesta harmonics — no harsh static noise or external audio licenses needed.
"""

import math
import os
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
AMBIENT_SOUNDS = ["lofi", "lounge", "piano", "dream", "bossa", "cafe", "harp", "synth"]


class AudioManager:
    """Plays the alarm and the ambient music on separate channels and volumes."""

    AMBIENT_CHANNEL = 0
    ALARM_CHANNEL = 1

    def __init__(self, ambient_volume=0.4, alarm_volume=0.8, track="lofi"):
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
        folder = json_storage.DATA_DIR / "sounds_melodic"
        folder.mkdir(parents=True, exist_ok=True)
        generators = {
            "work_done": lambda: _chime([523.25, 659.25, 783.99]),
            "break_done": lambda: _chime([783.99, 659.25, 523.25]),
            "session_start": lambda: _chime([659.25]),
            "lofi": _lofi_rhodes,
            "lounge": _elevator_lounge,
            "piano": _calm_piano,
            "dream": _dream_celesta,
            "bossa": _sunset_bossa,
            "cafe": _cozy_cafe,
            "harp": _gentle_harp,
            "synth": _warm_synth,
        }
        for name, generate in generators.items():
            path = folder / f"{name}.wav"
            if not path.exists():
                _write_wav(path, generate())
            self._sounds[name] = pygame.mixer.Sound(str(path))

    def play_alarm(self, name):
        """Play a short signal. The ambient music keeps playing on its channel."""
        if not self.available:
            return
        channel = pygame.mixer.Channel(self.ALARM_CHANNEL)
        channel.set_volume(self.alarm_volume)
        channel.play(self._sounds[name])

    def toggle_ambient(self):
        """Start or pause the ambient music. Return the new state."""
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
        """Switch to the next ambient track and return its name."""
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
    data = array("h", (int(max(-0.98, min(0.98, s)) * 32767) for s in samples))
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


def _mix_note(buf, start_sec, freq, duration, volume=0.14, decay=1.8, warmth=0.22, vibrato=0.0):
    """Mix a warm electric-piano / celesta tone into `buf` with seamless loop wrap."""
    total = len(buf)
    start = int(start_sec * SAMPLE_RATE)
    count = int(duration * SAMPLE_RATE)
    attack = max(1, int(0.025 * SAMPLE_RATE))
    release = max(1, int(0.06 * SAMPLE_RATE))
    two_pi = 2.0 * math.pi

    for i in range(count):
        t = i / SAMPLE_RATE
        # Smooth attack and release prevent any clicks.
        env = math.exp(-decay * t)
        if i < attack:
            env *= 0.5 * (1.0 - math.cos(math.pi * i / attack))
        if i > count - release:
            env *= (count - i) / release
        if vibrato:
            env *= 1.0 + vibrato * math.sin(two_pi * 4.2 * t)

        phase = two_pi * freq * t
        sample = math.sin(phase) + warmth * math.exp(-2.5 * t) * math.sin(2.0 * phase)
        buf[(start + i) % total] += volume * env * sample


def _lofi_rhodes():
    """Warm, relaxing Rhodes electric-piano chord progression (Fmaj7 -> Em7 -> Dm9 -> Cmaj9)."""
    seconds = 12.0
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    chords = [
        (0.0, 174.61, (261.63, 329.63, 349.23, 440.00), 523.25),  # Fmaj7
        (3.0, 164.81, (246.94, 293.66, 329.63, 392.00), 493.88),  # Em7
        (6.0, 146.83, (261.63, 329.63, 349.23, 440.00), 523.25),  # Dm9
        (9.0, 130.81, (246.94, 293.66, 329.63, 392.00), 440.00),  # Cmaj9
    ]
    for bar_start, bass, notes, top_note in chords:
        _mix_note(buf, bar_start, bass, 2.9, volume=0.14, decay=1.1, warmth=0.10)
        for idx, note in enumerate(notes):
            # Gentle human strum across the chord keys.
            _mix_note(
                buf,
                bar_start + idx * 0.04,
                note,
                2.8,
                volume=0.10,
                decay=1.3,
                warmth=0.25,
                vibrato=0.06,
            )
        # Soft single grace note halfway through each bar.
        _mix_note(buf, bar_start + 1.6, top_note, 1.4, volume=0.08, decay=2.0, warmth=0.18)
    return buf


def _elevator_lounge():
    """Cozy bossa-nova / elevator lounge jazz (Dm9 -> G13 -> Cmaj9 -> A7alt)."""
    seconds = 12.8
    beat = 0.8  # 75 BPM relaxed lounge tempo
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    bars = [
        (146.83, 220.00, (329.63, 349.23, 440.00, 523.25), (587.33, 523.25)),  # Dm9
        (196.00, 146.83, (329.63, 349.23, 440.00, 493.88), (659.25, 587.33)),  # G13
        (130.81, 196.00, (293.66, 329.63, 392.00, 493.88), (523.25, 493.88)),  # Cmaj9
        (110.00, 164.81, (277.18, 329.63, 392.00, 440.00), (523.25, 440.00)),  # A7
    ]
    for bar_idx, (root, fifth, chord, melody) in enumerate(bars):
        t0 = bar_idx * 4 * beat
        # Soft bossa bass on beat 1 and beat 3.
        _mix_note(buf, t0, root, 1.4, volume=0.15, decay=1.8, warmth=0.08)
        _mix_note(buf, t0 + 2 * beat, fifth, 1.3, volume=0.13, decay=1.9, warmth=0.08)
        # Gentle syncopated lounge chord comps (beat 1 and the "and" of beat 2).
        for offset, vol in ((0.0, 0.085), (1.5 * beat, 0.075), (3.0 * beat, 0.065)):
            for note in chord:
                _mix_note(
                    buf,
                    t0 + offset,
                    note,
                    1.2,
                    volume=vol,
                    decay=2.3,
                    warmth=0.22,
                    vibrato=0.08,
                )
        # Warm vibraphone lounge melody notes.
        _mix_note(buf, t0 + 1.0 * beat, melody[0], 1.3, volume=0.08, decay=2.1, warmth=0.12, vibrato=0.12)
        _mix_note(buf, t0 + 2.5 * beat, melody[1], 1.4, volume=0.08, decay=2.1, warmth=0.12, vibrato=0.12)
    return buf


def _calm_piano():
    """Slow, peaceful Satie-inspired 3/4 piano lullaby (Gmaj7 <-> Dmaj7)."""
    seconds = 14.4
    beat = 0.9  # Slow, breathing waltz pulse
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    bars = [
        (196.00, (293.66, 369.99, 493.88), (739.99, None)),      # Gmaj7
        (146.83, (277.18, 369.99, 440.00), (659.25, 587.33)),    # Dmaj7
        (196.00, (293.66, 369.99, 493.88), (587.33, 739.99)),    # Gmaj7
        (146.83, (277.18, 369.99, 440.00), (554.37, None)),      # Dmaj7
    ]
    for idx, (bass, chord, melody) in enumerate(bars):
        t0 = idx * 4 * beat
        _mix_note(buf, t0, bass, 3.2, volume=0.14, decay=1.0, warmth=0.15)
        for note in chord:
            _mix_note(buf, t0 + beat, note, 2.5, volume=0.085, decay=1.4, warmth=0.20)
        if melody[0]:
            _mix_note(buf, t0 + 2 * beat, melody[0], 2.0, volume=0.09, decay=1.6, warmth=0.22)
        if melody[1]:
            _mix_note(buf, t0 + 3 * beat, melody[1], 1.8, volume=0.08, decay=1.7, warmth=0.22)
    return buf


def _dream_celesta():
    """Gentle music-box / celesta arpeggios floating over a warm pad."""
    seconds = 12.0
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    patterns = [
        (130.81, (261.63, 329.63, 392.00, 493.88, 523.25, 392.00)),  # Cmaj7
        (110.00, (261.63, 329.63, 392.00, 493.88, 440.00, 329.63)),  # Am9
        (174.61, (261.63, 349.23, 440.00, 523.25, 440.00, 349.23)),  # Fmaj7
        (196.00, (293.66, 392.00, 440.00, 493.88, 392.00, 293.66)),  # G6
    ]
    for bar_idx, (pad_root, arp) in enumerate(patterns):
        t0 = bar_idx * 3.0
        _mix_note(buf, t0, pad_root, 3.1, volume=0.11, decay=0.8, warmth=0.05)
        for step, note in enumerate(arp):
            _mix_note(buf, t0 + step * 0.5, note, 1.4, volume=0.085, decay=2.4, warmth=0.15)
    return buf


def _sunset_bossa():
    """Warm sunset bossa-nova groove (Fmaj9 -> G6 -> Em7 -> Am9)."""
    seconds = 12.0
    beat = 0.75
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    bars = [
        (174.61, 130.81, (261.63, 329.63, 392.00, 440.00), (523.25, 587.33)),  # Fmaj9
        (196.00, 146.83, (293.66, 329.63, 392.00, 493.88), (659.25, 587.33)),  # G6
        (164.81, 123.47, (246.94, 293.66, 392.00, 493.88), (587.33, 493.88)),  # Em7
        (110.00, 164.81, (246.94, 261.63, 329.63, 392.00), (523.25, 440.00)),  # Am9
    ]
    for idx, (b1, b2, chord, top) in enumerate(bars):
        t0 = idx * 4 * beat
        _mix_note(buf, t0, b1, 1.3, volume=0.14, decay=1.9, warmth=0.08)
        _mix_note(buf, t0 + 2 * beat, b2, 1.2, volume=0.13, decay=2.0, warmth=0.08)
        for off in (0.5 * beat, 1.75 * beat, 3.0 * beat):
            for n in chord:
                _mix_note(buf, t0 + off, n, 1.0, volume=0.075, decay=2.5, warmth=0.20)
        _mix_note(buf, t0 + 1.0 * beat, top[0], 1.1, volume=0.075, decay=2.2, warmth=0.14, vibrato=0.10)
        _mix_note(buf, t0 + 2.5 * beat, top[1], 1.2, volume=0.075, decay=2.2, warmth=0.14, vibrato=0.10)
    return buf


def _cozy_cafe():
    """Late-night coffee-shop jazz waltz on mellow electric piano."""
    seconds = 10.8
    beat = 0.9
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    bars = [
        (130.81, (246.94, 293.66, 329.63, 392.00), 587.33),  # Cmaj9
        (110.00, (261.63, 329.63, 392.00, 440.00), 523.25),  # Am7
        (146.83, (261.63, 329.63, 349.23, 440.00), 523.25),  # Dm9
        (196.00, (246.94, 293.66, 349.23, 440.00), 493.88),  # G9
    ]
    for idx, (bass, chord, bell) in enumerate(bars):
        t0 = idx * 3 * beat
        _mix_note(buf, t0, bass, 2.5, volume=0.14, decay=1.3, warmth=0.10)
        for k, n in enumerate(chord):
            _mix_note(buf, t0 + beat + k * 0.03, n, 1.8, volume=0.085, decay=1.8, warmth=0.22, vibrato=0.07)
        _mix_note(buf, t0 + 2 * beat, bell, 1.4, volume=0.08, decay=2.0, warmth=0.15, vibrato=0.10)
    return buf


def _gentle_harp():
    """Peaceful pentatonic spa harp cascading softly."""
    seconds = 12.0
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    phrases = [
        (130.81, (261.63, 293.66, 329.63, 392.00, 440.00, 523.25, 440.00, 392.00)),
        (174.61, (261.63, 349.23, 392.00, 440.00, 523.25, 587.33, 523.25, 440.00)),
        (110.00, (220.00, 261.63, 329.63, 392.00, 440.00, 523.25, 392.00, 329.63)),
        (196.00, (246.94, 293.66, 392.00, 440.00, 493.88, 587.33, 493.88, 392.00)),
    ]
    for bar_idx, (bass, notes) in enumerate(phrases):
        t0 = bar_idx * 3.0
        _mix_note(buf, t0, bass, 2.9, volume=0.12, decay=1.0, warmth=0.06)
        for step, n in enumerate(notes):
            _mix_note(buf, t0 + step * 0.375, n, 1.5, volume=0.08, decay=2.3, warmth=0.28)
    return buf


def _warm_synth():
    """Velvet ambient synth pad chords breathing slowly."""
    seconds = 12.0
    buf = [0.0] * int(SAMPLE_RATE * seconds)
    chords = [
        (130.81, (261.63, 329.63, 392.00, 493.88)),  # Cmaj7
        (164.81, (246.94, 329.63, 392.00, 493.88)),  # Em7
        (174.61, (261.63, 349.23, 440.00, 523.25)),  # Fmaj7
        (196.00, (293.66, 349.23, 440.00, 523.25)),  # G9sus4
    ]
    for idx, (bass, notes) in enumerate(chords):
        t0 = idx * 3.0
        _mix_note(buf, t0, bass, 3.3, volume=0.12, decay=0.65, warmth=0.05, vibrato=0.05)
        for n in notes:
            _mix_note(buf, t0, n, 3.3, volume=0.075, decay=0.70, warmth=0.08, vibrato=0.08)
    return buf
