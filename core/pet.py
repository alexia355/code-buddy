"""Virtual axolotl companion logic, independent of the user interface."""

from enum import Enum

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
        "Check your posture! Sit tall for a second ♡",
        "Got a small task we can knock out together?",
        "Just floating in my little terminal tank~",
        "Don't forget to blink and stretch your wrists!",
        "One tiny commit at a time — you're doing great!",
        "Press Start whenever you want to lock in!",
        "Is your water bottle nearby? Hydrate check ♡",
        "My gills are wiggling — must be a good coding day!",
    ],
    Mood.STUDYING: [
        "Focus mode on! Thinking through this with you~",
        "Remember the 20-20-20 rule: rest your eyes for 20s!",
        "One small step at a time — your code is coming together!",
        "Deep focus! No distractions, just clean Python~",
        "Stuck on a bug? Try explaining it to me out loud!",
        "You've got this! Every error message is just a clue.",
        "Keep going — break time will feel so earned!",
        "Shhh... brain in progress. Sip some water too ♡",
        "Small functions, clear names, calm mind~",
        "I'm watching the clock so you don't have to!",
    ],
    Mood.EATING: [
        "Nom nom!! Thanks for the strawberry!",
        "Yum! Completed tasks are my favorite snack!",
        "Sweetest strawberry ever — +15 happiness ♡",
        "Crunch crunch! Another task off your list!",
        "You worked hard, I eat well — best teamwork!",
        "Best coding snack in the terminal! Thank you~",
        "Ooh, a fresh strawberry! Keep those tasks coming!",
        "Happy axolotl tummy! Proud of you ♡",
        "Task done, snack earned — unstoppable duo!",
        "Nom! That tasted like clean, bug-free code!",
    ],
    Mood.SLEEPING: [
        "zZz... break time! Stretch your back and shoulders~",
        "Resting my little gills while you take a breather...",
        "Step away from the screen for a minute... zZz",
        "Roll your shoulders back and take a deep breath~",
        "Dreaming of pink strawberries and passing tests... zZz",
        "Stand up, grab some water, recharge your brain!",
        "Nap mode activated — see you next focus session~",
        "Look out a window for a bit to rest your eyes... zZz",
        "Cozy break vibes... no debugging allowed right now!",
        "Recharging energy bars... zZz ♡",
    ],
    Mood.STRESSED: [
        "Phew, CPU > 80%! Compiling something big?",
        "It's getting toasty in the terminal!",
        "Whoa, your laptop fans are working overtime!",
        "Hang in there! Heavy build in progress...",
        "Did you open 47 browser tabs again?!",
        "My tank water is getting warm from this CPU load!",
        "Big crunch happening — stay calm and let it finish!",
        "Whoa!! Lots of math happening under the hood!",
        "Deep breaths while the processor cools down~",
        "CPU spike! Good thing I'm a tough little axolotl!",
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

    def rename(self, new_name: str) -> str:
        """Change the axolotl's name and save it to pet_state.json."""
        cleaned = new_name.strip()
        if not cleaned or len(cleaned) > 20:
            raise ValueError("Name must be between 1 and 20 characters")
        self.name = cleaned
        self.save()
        return self.name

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
