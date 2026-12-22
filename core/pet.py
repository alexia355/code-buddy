"""Virtual axolotl companion logic, independent of the user interface."""

from enum import Enum

from storage import json_storage

PET_FILE = "pet_state.json"


class Activity(Enum):
    """What the axolotl is actually doing based on the user's session."""

    IDLE = "idle"
    STUDYING = "studying"
    SLEEPING = "sleeping"


class Mood(Enum):
    """What is currently shown on screen (eating and stress override activity)."""

    IDLE = "idle"
    STUDYING = "studying"
    SLEEPING = "sleeping"
    EATING = "eating"
    STRESSED = "stressed"


QUIPS = {
    Mood.IDLE: [
        "Drink a sip of water! Keeping you company ♡",
        "Unclench your jaw and relax your shoulders~",
        "Ready whenever you want to start a focus session!",
    ],
    Mood.STUDYING: [
        "Focus mode on! Thinking through this with you~",
        "Remember the 20-20-20 rule: rest your eyes for 20s!",
        "One small step at a time — your code is coming together!",
    ],
    Mood.EATING: [
        "Nom nom!! Thanks for the strawberry!",
        "Yum! Completed tasks are my favorite snack!",
    ],
    Mood.SLEEPING: [
        "zZz... break time! Stretch your back and shoulders~",
        "Resting my little gills while you take a breather...",
    ],
    Mood.STRESSED: [
        "Phew, CPU > 80%! Compiling something big?",
        "It's getting toasty in the terminal!",
    ],
}


def _clamp(value: int, low: int = 0, high: int = 100) -> int:
    return max(low, min(high, int(value)))


class Axolotl:
    """Tracks the companion's activity, temporary mood overrides, and stats.

    Like PomodoroTimer, this class does not run its own clock: the UI passes
    elapsed seconds to `tick(elapsed)`, making unit tests fast and predictable.
    """

    EATING_DURATION = 4.0
    REMINDER_INTERVAL = 300.0  # Rotate coding reminders every 5 minutes.

    def __init__(self, name: str = "Axie", load_saved: bool = True):
        self.name = name
        self.hunger = 20
        self.happiness = 80
        self.tasks_fed = 0
        self.activity = Activity.IDLE
        self.is_stressed = False
        self._eating_remaining = 0.0
        self._reminder_elapsed = 0.0
        self._quip_index = 0

        if load_saved:
            self.load()

    @property
    def mood(self) -> Mood:
        """Visual mood: temporary states (eating, CPU stress) override activity."""
        if self._eating_remaining > 0:
            return Mood.EATING
        if self.is_stressed:
            return Mood.STRESSED
        return Mood(self.activity.value)

    @property
    def fullness(self) -> int:
        """Convenience inverse of hunger (0 = starving, 100 = completely full)."""
        return 100 - self.hunger

    @property
    def speech(self) -> str:
        """Current reminder or reaction line shown in the speech bubble."""
        lines = QUIPS[self.mood]
        return lines[self._quip_index % len(lines)]

    def feed(self, duration: float | None = None) -> None:
        """Reward the axolotl when a task is completed."""
        self.hunger = _clamp(self.hunger - 25)
        self.happiness = _clamp(self.happiness + 15)
        self.tasks_fed += 1
        self._eating_remaining = self.EATING_DURATION if duration is None else max(0.0, duration)
        self._quip_index = 0
        self.save()

    def start_studying(self) -> None:
        """Switch the underlying activity to studying (Pomodoro focus started)."""
        self.activity = Activity.STUDYING
        self._quip_index = 0

    def rest(self) -> None:
        """Switch the underlying activity to sleeping (Pomodoro break started)."""
        self.activity = Activity.SLEEPING
        self.happiness = _clamp(self.happiness + 5)
        self._quip_index = 0
        self.save()

    def go_idle(self) -> None:
        """Return the underlying activity to idle (timer paused or reset)."""
        self.activity = Activity.IDLE
        self._quip_index = 0

    def set_stressed(self, stressed: bool) -> None:
        """React to high CPU usage without forgetting the underlying activity."""
        changed = self.is_stressed != bool(stressed)
        self.is_stressed = bool(stressed)
        if changed:
            self._quip_index = 0

    def pet(self) -> str:
        """Interact with the companion: boost happiness and cycle its message."""
        self.happiness = _clamp(self.happiness + 5)
        self._quip_index += 1
        self.save()
        return self.speech

    def tick(self, elapsed: float = 1.0) -> None:
        """Advance temporary eating timer and periodic coding reminders."""
        if elapsed <= 0:
            return
        if self._eating_remaining > 0:
            self._eating_remaining = max(0.0, self._eating_remaining - elapsed)
            if self._eating_remaining == 0:
                self._quip_index = 0

        self._reminder_elapsed += elapsed
        if self._reminder_elapsed >= self.REMINDER_INTERVAL:
            self._reminder_elapsed = 0.0
            self._quip_index += 1

    def save(self) -> bool:
        """Persist companion stats to pet_state.json."""
        return json_storage.save_data(
            PET_FILE,
            {
                "name": self.name,
                "hunger": self.hunger,
                "happiness": self.happiness,
                "tasks_fed": self.tasks_fed,
            },
        )

    def load(self) -> None:
        """Restore saved stats if pet_state.json exists and is valid."""
        data = json_storage.load_data(PET_FILE, {})
        if not data:
            return
        if isinstance(data.get("name"), str) and data["name"].strip():
            self.name = data["name"].strip()
        if isinstance(data.get("hunger"), (int, float)):
            self.hunger = _clamp(data["hunger"])
        if isinstance(data.get("happiness"), (int, float)):
            self.happiness = _clamp(data["happiness"])
        if isinstance(data.get("tasks_fed"), int) and data["tasks_fed"] >= 0:
            self.tasks_fed = data["tasks_fed"]
