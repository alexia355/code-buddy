"""Virtual axolotl companion logic, independent of the user interface."""

from enum import Enum
import random

from storage import json_storage

PET_FILE = "pet_state.json"

# Color palette for the single pixel-art body template (UI renders pairs of rows as ▀ ▄ █).
PALETTE: dict[str, str | None] = {
    ".": None,        # Transparent panel background
    "P": "#f26b9c",   # Axolotl pink outline & gills
    "W": "#fff5f8",   # Creamy white body
    "B": "#ff9ebb",   # Soft pink cheek blush
    "E": "#4c2c3b",   # Dark plum eyes & worried eyebrows
    "G": "#2dd4bf",   # Teal accent
    "R": "#ff3b6b",   # Strawberry red
    "L": "#4ade80",   # Strawberry green leaf
    "S": "#38bdf8",   # Blue sweat drop
    "Y": "#f9e2af",   # Studying lightbulb yellow
    "M": "#94a3b8",   # Lightbulb screw base
}

# Single 44x32 body template: every mood swaps only the top sky, gills, eyes, mouth, or paws.
BASE_BODY: tuple[str, ...] = (
    "............................................",
    "............................................",
    "............................................",
    "............................................",
    "............................................",
    "............................................",
    "....PP............................PP........",
    "...PPPP..........................PPPP.......",
    "...PPPPP......PPPPPPPPPPPP......PPPPP.......",
    "....PPPPP...PPWWWWWWWWWWWWPP...PPPPP........",
    ".....PPPP..PWWWWWWWWWWWWWWWWP..PPPP.........",
    ".PPP..PP..PWWWWWWWWWWWWWWWWWWP..PP..PPP.....",
    "PPPPP....PWWWWWWWWWWWWWWWWWWWWP....PPPPP....",
    ".PPPPP...PWWWWWWWWWWWWWWWWWWWWP...PPPPP.....",
    "..PPPP..PWWWWWWWWWWWWWWWWWWWWWWP..PPPP......",
    "........PWWWWWWWWWWWWWWWWWWWWWWP............",
    "..PPP...PWWWWEEWWWWWWWWWWEEWWWWP...PPP......",
    ".PPPPP..PWWWWEEWWWWWWWWWWEEWWWWP..PPPPP.....",
    ".PPPPP..PWWBWBWWWPWPWPWWWBWBWWWP..PPPPP.....",
    "..PPP...PWBWBWWWWWPWPWWWWWBWBWWP...PPP......",
    "........PWWWWWWWWWWWWWWWWWWWWWWP............",
    ".........PWWWWWWWWWWWWWWWWWWWWP.............",
    "..........PPWWWWWWWWWWWWWWWWPP..............",
    "............PPPPWWWWWWWWPPPP................",
    "...............PWWWWWWWWP........PPP........",
    "..............PWWWWWWWWWWP......PWWP........",
    ".............PWWWPWWWWPWWWP....PWWP.........",
    ".............PWWP.PPPP.PWWP..PPWWP..........",
    ".............PWWP......PWWPPPWWPP...........",
    "..............PP........PPPPPPP.............",
    "............................................",
    "............................................",
)


def _stamp(grid: list[list[str]], row0: int, col0: int, lines: tuple[str, ...]) -> None:
    """Copy non-space pixels onto the template grid at (row0, col0)."""
    for dr, line in enumerate(lines):
        for dc, ch in enumerate(line):
            if ch != " ":
                grid[row0 + dr][col0 + dc] = ch


def build_frame(mood: "Mood", step: int = 0) -> tuple[list[list[str]], list[tuple[int, int, str, str]]]:
    """Build one animation frame from BASE_BODY for the given mood and step.

    Returns (pixel_grid, text_overlays), where text_overlays holds crisp
    terminal characters like sleeping 'z' and 'Z' at (text_row, col, char, color).
    """
    grid = [list(row) for row in BASE_BODY]
    overlays: list[tuple[int, int, str, str]] = []
    phase = step % 2

    # Gentle gill wiggle on odd frames.
    if phase == 1:
        grid[11][1] = "."
        grid[14][2] = "P"
        grid[11][38] = "."
        grid[14][37] = "P"

    if mood is Mood.IDLE:
        _stamp(
            grid,
            phase,
            36,
            (
                ".PP.PP.",
                "PWWPWWP",
                "PWWWWWP",
                ".PWWWP.",
                "..PWP..",
                "...P...",
            ),
        )
    elif mood is Mood.STUDYING:
        bulb = (
            ("  YYY  ", " YYWYY ", " YYYYY ", "  YYY  ", "  MMM  ")
            if phase == 0
            else ("Y YYY Y", " YYWYY ", " YYYYY ", "Y YYY Y", "  MMM  ")
        )
        _stamp(grid, 0, 36, bulb)
    elif mood is Mood.EATING:
        # Happy ^ ^ eyes
        for r in (16, 17):
            for c in (12, 13, 14, 15, 23, 24, 25, 26):
                grid[r][c] = "W"
        _stamp(grid, 16, 12, (" EE ", "E  E"))
        _stamp(grid, 16, 23, (" EE ", "E  E"))
        if phase == 0:
            # Open mouth + whole strawberry held between paws
            for r in (18, 19):
                for c in range(17, 22):
                    grid[r][c] = "W"
            _stamp(grid, 18, 18, ("PPP", "PPP"))
            _stamp(grid, 25, 17, (" LLL ", "RRRRR", "RWRRR", " RRR ", "  R  "))
        else:
            # Happy chewing 'w' mouth + bitten strawberry
            _stamp(grid, 25, 17, (" .L. ", "..RRR", "..RRR", " .RR ", "  R  "))
    elif mood is Mood.HAPPY:
        # Petted reaction: happy ^ ^ eyes + two dainty mini hearts dancing high above head.
        for r in (16, 17):
            for c in (12, 13, 14, 15, 23, 24, 25, 26):
                grid[r][c] = "W"
        _stamp(grid, 16, 12, (" EE ", "E  E"))
        _stamp(grid, 16, 23, (" EE ", "E  E"))
        mini_heart = (".P.P.", "PPPPP", ".PPP.", "..P..")
        _stamp(grid, phase, 12, mini_heart)
        _stamp(grid, 1 - phase, 22, mini_heart)
    elif mood is Mood.SLEEPING:
        for r in (16, 17):
            for c in (12, 13, 14, 15, 23, 24, 25, 26):
                grid[r][c] = "W"
        _stamp(grid, 16, 12, ("E  E", " EE "))
        _stamp(grid, 16, 23, ("E  E", " EE "))
        for r in (18, 19):
            for c in range(17, 22):
                grid[r][c] = "W"
        grid[19][19] = "P"
        if phase == 0:
            overlays = [(0, 37, "Z", "#5eead4"), (1, 34, "z", "#94e2d5")]
        else:
            overlays = [
                (0, 38, "Z", "#5eead4"),
                (1, 35, "z", "#94e2d5"),
                (2, 32, "z", "#a6adc8"),
            ]
    elif mood is Mood.STRESSED:
        # Keep the cute 2x2 eyes, add worried brows, small pout, and blue sweat drop.
        _stamp(grid, 14, 12, ("  E", "EE "))
        _stamp(grid, 14, 24, ("E  ", " EE"))
        _stamp(grid, 11 + phase, 26, (" S ", "SSS", " S "))
        for r in (18, 19):
            for c in range(17, 22):
                grid[r][c] = "W"
        _stamp(grid, 18, 17, ("WPPPW", "PWWWP"))

    return grid, overlays


class Activity(Enum):
    """What the axolotl is actually doing based on the user's session."""

    IDLE = "idle"
    STUDYING = "studying"
    SLEEPING = "sleeping"


class Mood(Enum):
    """What is currently shown on screen (temporary reactions override activity)."""

    IDLE = "idle"
    STUDYING = "studying"
    SLEEPING = "sleeping"
    EATING = "eating"
    HAPPY = "happy"
    STRESSED = "stressed"


QUIPS = {
    Mood.IDLE: [
        "Quick water check — take a sip ♡",
        "Unclench your jaw and drop your shoulders.",
        "Ready whenever you want to start a session.",
        "Posture check: un-shrimp from the screen for a second.",
        "Got one small task we can cross off first?",
        "Just floating around my little tank.",
        "Stretch your wrists and blink a few times.",
        "One small commit at a time.",
        "Press Start whenever you want to lock in.",
        "Is your water glass empty? Refill time.",
        "No rush — pick the easiest task to warm up.",
        "Clean desk, calm brain.",
        "Save your open files just in case.",
        "Long session today? Remember to pace yourself.",
        "Hanging out here whenever you need a break.",
        "What are we building next?",
    ],
    Mood.STUDYING: [
        "Focus mode on — let's get this working.",
        "20-20-20 rule: look across the room for 20 seconds.",
        "Step by step — don't try to fix five things at once.",
        "Stuck? Read the error message from the bottom line up.",
        "Try printing what the variable actually holds.",
        "Every weird bug makes sense once you spot it.",
        "Break time isn't far — stay with this one piece.",
        "Sip some water while you read through that function.",
        "Small functions and clear names save future you.",
        "I'm watching the timer so you don't have to.",
        "If it works, commit it before refactoring.",
        "Take a slow breath — you're making progress.",
        "Test one change at a time so you know what fixed it.",
        "Good momentum right now.",
        "Write the simplest version first, polish second.",
        "Eyes getting tired? Blink and sit back a little.",
    ],
    Mood.EATING: [
        "Thanks for the strawberry!",
        "One less thing on your to-do list.",
        "Fresh strawberry — +15 happiness ♡",
        "Checked off and saved. Nice work.",
        "Best snack in the terminal.",
        "That task had no chance.",
        "Good trade: you finish tasks, I get berries.",
        "Progress looks good on that list.",
        "Snack break approved.",
        "Another box ticked — keep the streak going.",
        "Sweet! What's next on the list?",
        "Happy axolotl, shorter to-do list.",
    ],
    Mood.HAPPY: [
        "Thanks for checking in on me ♡",
        "Happy gill wiggles!",
        "+5 happiness — okay, I'm cheered up.",
        "Best desk buddy gig ever ♡",
        "Little head pat appreciated!",
        "All recharged — let's keep going.",
        "Cozy vibes in the tank right now ♡",
        "Always glad to keep you company.",
        "Quick hi break! Don't forget water too.",
        "Feeling extra pink and happy right now ♡",
    ],
    Mood.SLEEPING: [
        "Break time — step away from the keyboard for a bit.",
        "Roll your shoulders back and take a slow breath.",
        "Stand up and stretch your legs for a minute.",
        "Look out a window to rest your eyes.",
        "No debugging on break — let your brain reset.",
        "Go grab water or tea before the next round.",
        "Resting my gills until the bell rings... zZz",
        "Five minutes away often solves the bug for you.",
        "Shake out your hands and relax your neck.",
        "Quiet break mode... zZz",
        "Recharging for the next focus block.",
        "Close your eyes for twenty seconds.",
    ],
    Mood.STRESSED: [
        "CPU is over 80% — heavy build running?",
        "Fans are spinning up! Something big is compiling.",
        "How many browser tabs do we have open right now?",
        "Processor is working hard — give it a second.",
        "Tank water's getting warm from that CPU spike!",
        "Heavy lifting under the hood right now.",
        "Let the machine finish chewing on that workload.",
        "High CPU load detected — hanging on tight!",
        "Big computation in progress...",
        "Hopefully that's a compiler and not an infinite loop!",
        "Laptop's earning its keep right now.",
        "Waiting for the CPU to cool back down.",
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
    PET_DURATION = 3.5
    REMINDER_MIN = 180.0
    REMINDER_INTERVAL = 300.0  # Rotate coding reminders randomly every 3 to 5 minutes.
    HUNGER_DECAY_INTERVAL = 360.0     # Gets +5 hungrier (-5 Food) every 6 minutes.
    HAPPINESS_DECAY_INTERVAL = 480.0  # Loses 5 happiness every 8 minutes without interaction.

    def __init__(self, name: str = "Axie", load_saved: bool = True):
        self.name = name
        self.hunger = 20
        self.happiness = 80
        self.tasks_fed = 0
        self.activity = Activity.IDLE
        self.is_stressed = False
        self._eating_remaining = 0.0
        self._petted_remaining = 0.0
        self._reminder_elapsed = 0.0
        self._hunger_elapsed = 0.0
        self._happiness_elapsed = 0.0
        self._next_reminder = self._roll_reminder_delay()
        self._quip_index = 0

        if load_saved:
            self.load()

    @classmethod
    def _roll_reminder_delay(cls) -> float:
        return random.uniform(cls.REMINDER_MIN, cls.REMINDER_INTERVAL)

    def _pick_random_quip(self) -> None:
        """Choose a random message for the current mood without repeating the last one."""
        lines = QUIPS[self.mood]
        if len(lines) <= 1:
            self._quip_index = 0
            return
        current = self._quip_index % len(lines)
        choices = [idx for idx in range(len(lines)) if idx != current]
        self._quip_index = random.choice(choices)
        self._reminder_elapsed = 0.0
        self._next_reminder = self._roll_reminder_delay()

    @property
    def mood(self) -> Mood:
        """Visual mood: temporary states (eating, petted, CPU stress) override activity."""
        if self._eating_remaining > 0:
            return Mood.EATING
        if self._petted_remaining > 0:
            return Mood.HAPPY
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

    def current_frame(
        self, step: int = 0
    ) -> tuple[list[list[str]], list[tuple[int, int, str, str]]]:
        """Return the pixel grid and text overlays for the current mood and animation step."""
        return build_frame(self.mood, step)

    def feed(self, duration: float | None = None) -> None:
        """Reward the axolotl when a task is completed."""
        self.hunger = _clamp(self.hunger - 25)
        self.happiness = _clamp(self.happiness + 15)
        self.tasks_fed += 1
        self._eating_remaining = self.EATING_DURATION if duration is None else max(0.0, duration)
        self._pick_random_quip()
        self.save()

    def start_studying(self) -> None:
        """Switch the underlying activity to studying (Pomodoro focus started)."""
        self.activity = Activity.STUDYING
        self._pick_random_quip()

    def rest(self) -> None:
        """Switch the underlying activity to sleeping (Pomodoro break started)."""
        self.activity = Activity.SLEEPING
        self.happiness = _clamp(self.happiness + 5)
        self._pick_random_quip()
        self.save()

    def go_idle(self) -> None:
        """Return the underlying activity to idle (timer paused or reset)."""
        self.activity = Activity.IDLE
        self._pick_random_quip()

    def set_stressed(self, stressed: bool) -> None:
        """React to high CPU usage without forgetting the underlying activity."""
        changed = self.is_stressed != bool(stressed)
        self.is_stressed = bool(stressed)
        if changed:
            self._pick_random_quip()

    def pet(self, duration: float | None = None) -> str:
        """Pet the companion: trigger happy hearts state, boost happiness, and new message."""
        self.happiness = _clamp(self.happiness + 5)
        self._petted_remaining = self.PET_DURATION if duration is None else max(0.0, duration)
        self._pick_random_quip()
        self.save()
        return self.speech

    def rename(self, new_name: str) -> str:
        """Change the axolotl's name and save it to pet_state.json."""
        cleaned = new_name.strip()
        if not cleaned or len(cleaned) > 20:
            raise ValueError("Name must be between 1 and 20 characters")
        self.name = cleaned
        self.save()
        return self.name

    def tick(self, elapsed: float = 1.0) -> None:
        """Advance temporary reactions, gradual hunger/happiness drain, and reminders."""
        if elapsed <= 0:
            return
        previous_mood = self.mood
        if self._eating_remaining > 0:
            self._eating_remaining = max(0.0, self._eating_remaining - elapsed)
        if self._petted_remaining > 0:
            self._petted_remaining = max(0.0, self._petted_remaining - elapsed)

        # Gradual Tamagotchi stat decay over long sessions so feeding & petting matter.
        self._hunger_elapsed += elapsed
        while self._hunger_elapsed >= self.HUNGER_DECAY_INTERVAL:
            self._hunger_elapsed -= self.HUNGER_DECAY_INTERVAL
            self.hunger = _clamp(self.hunger + 5)

        self._happiness_elapsed += elapsed
        while self._happiness_elapsed >= self.HAPPINESS_DECAY_INTERVAL:
            self._happiness_elapsed -= self.HAPPINESS_DECAY_INTERVAL
            self.happiness = _clamp(self.happiness - 5)

        if self.mood is not previous_mood:
            self._pick_random_quip()
            return

        self._reminder_elapsed += elapsed
        if self._reminder_elapsed >= self._next_reminder:
            self._pick_random_quip()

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
