"""Axolotl companion panel: half-block pixel renderer, speech bubble, and 0.5s animation."""

import random

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static

from core.pet import PALETTE, Axolotl, Mood

MOOD_LABELS = {
    Mood.IDLE: "● Idle",
    Mood.STUDYING: "✦ Studying",
    Mood.EATING: "♥ Eating",
    Mood.HAPPY: "♥ Happy",
    Mood.SLEEPING: "zZz Sleeping",
    Mood.STRESSED: "! High CPU",
}

WALK_OFFSETS = (0, 1, 2, 3, 4, 3, 2, 1)


def render_half_blocks(
    grid: list[list[str]],
    overlays: list[tuple[int, int, str, str]] | None = None,
    pad_left: int = 0,
    pad_right: int = 0,
    pad_top: int = 0,
    pad_bottom: int = 0,
) -> Text:
    """Convert a 2D palette grid into Rich half-block characters (▀, ▄, █).

    Every pair of pixel rows (2y, 2y + 1) becomes one terminal text line so
    each character cell displays two vertical pixels with independent colors.
    """
    overlay_map: dict[tuple[int, int], tuple[str, str]] = {}
    if overlays:
        for row, col, ch, color in overlays:
            overlay_map[(row, col)] = (ch, color)

    rendered = Text()
    width = len(grid[0])
    left_pad = " " * max(0, pad_left)
    right_pad = " " * max(0, pad_right)

    if pad_top > 0:
        rendered.append("\n" * pad_top)

    for y in range(0, len(grid), 2):
        line_index = y // 2
        if line_index > 0:
            rendered.append("\n")
        if left_pad:
            rendered.append(left_pad)

        top_row = grid[y]
        bot_row = grid[y + 1]
        for x in range(width):
            overlay = overlay_map.get((line_index, x))
            if overlay is not None:
                ch, color = overlay
                rendered.append(ch, style=f"bold {color}")
                continue

            top_color = PALETTE[top_row[x]]
            bot_color = PALETTE[bot_row[x]]
            if not top_color and not bot_color:
                rendered.append(" ")
            elif top_color and not bot_color:
                rendered.append("▀", style=top_color)
            elif not top_color and bot_color:
                rendered.append("▄", style=bot_color)
            elif top_color == bot_color:
                rendered.append("█", style=top_color)
            else:
                rendered.append("▀", style=f"{top_color} on {bot_color}")

        if right_pad:
            rendered.append(right_pad)

    if pad_bottom > 0:
        rendered.append("\n" * pad_bottom)

    return rendered


def format_bubble(message: str) -> Text:
    """Wrap the companion's reminder message in a rounded pink thought bubble."""
    inner = f" {message} "
    width = len(inner)
    bar = "─" * width
    dot_col = max(3, width // 4 + 2)

    bubble = Text()
    bubble.append(f"╭{bar}╮\n", style="#f5a9b8")
    bubble.append("│", style="#f5a9b8")
    bubble.append(inner, style="#fff0f5")
    bubble.append("│\n", style="#f5a9b8")
    bubble.append(f"╰{bar}╯\n", style="#f5a9b8")
    bubble.append(f"{' ' * dot_col}o\n", style="#f5a9b8")
    bubble.append(f"{' ' * (dot_col + 1)}°", style="#f5a9b8")
    return bubble


def _bar(value: int, filled_color: str = "#f5a9b8") -> Text:
    """Draw a compact 5-square meter (e.g. ■■■■□)."""
    filled = round(max(0, min(100, value)) / 20)
    meter = Text()
    meter.append("■" * filled, style=filled_color)
    meter.append("□" * (5 - filled), style="#585b70")
    return meter


class PetPanel(Vertical):
    """Displays the animated axolotl, speech bubble, stats, and pet interaction."""

    BINDINGS = [
        Binding("p", "pet", "Pet buddy", show=False),
    ]

    def __init__(self, pet: Axolotl, walk_enabled: bool = True):
        super().__init__(id="pet-panel", classes="panel")
        self.pet = pet
        self.walk_enabled = walk_enabled
        self._step = 0
        self._pos_x: int | None = None
        self._pos_y: int | None = None
        self._dir_x = 1
        self._dir_y = 1

    def compose(self) -> ComposeResult:
        yield Static(id="pet-bubble")
        yield Static(id="pet-art")
        yield Label(id="pet-stats")
        with Horizontal(classes="buttons"):
            yield Button("Pet ♡", id="pet-action", compact=True)
            yield Button("Walk: ON", id="walk-toggle", compact=True)
            yield Button("Rename", id="rename", compact=True)

    def on_mount(self) -> None:
        self.border_title = f"Axolotl · {self.pet.name}"
        # Note: Textual's Widget.__init__ reserves `self._animate = None`, so we use
        # `_tick_animation` to run every 0.5s without blocking keyboard input.
        self.set_interval(0.5, self._tick_animation)
        self.refresh_view()

    def on_resize(self) -> None:
        """Re-center the axolotl immediately whenever the terminal is resized."""
        self.refresh_view()

    def _tick_animation(self) -> None:
        """Advance the animation frame, roaming position, and companion timers every 0.5s."""
        self.pet.tick(0.5)
        self._step += 1
        self._step_roam()
        self.refresh_view()

    def _is_roaming(self) -> bool:
        """True when the axolotl should actively roam around its tank."""
        return self.walk_enabled and self.pet.mood in (Mood.IDLE, Mood.STRESSED)

    def _arena_bounds(self, sprite_width: int, sprite_height: int) -> tuple[int, int]:
        """Return (max_x, max_y) available inside the open tank arena."""
        art = self.query_one("#pet-art", Static)
        arena_w = art.size.width or self.content_size.width
        arena_h = art.size.height
        return max(0, arena_w - sprite_width), max(0, arena_h - sprite_height)

    def _step_roam(self) -> None:
        """Move the axolotl freely in 2D across the open tank arena."""
        sprite_w = 40 if self.pet.mood is Mood.IDLE else 44
        sprite_h = 12 if self.pet.mood is Mood.IDLE else 16
        max_x, max_y = self._arena_bounds(sprite_w, sprite_h)

        if not self._is_roaming() or (max_x == 0 and max_y == 0):
            # When paused briefly for Eating or Happy while Walk is ON, stay on the spot
            # instead of teleporting back to center!
            if self.walk_enabled and self.pet.mood in (Mood.EATING, Mood.HAPPY):
                if self._pos_x is not None and self._pos_y is not None:
                    self._pos_x = max(0, min(self._pos_x, max_x))
                    self._pos_y = max(0, min(self._pos_y, max_y))
                    return
            self._pos_x = max_x // 2
            self._pos_y = max_y // 2
            return

        if self._pos_x is None or self._pos_y is None:
            self._pos_x = max_x // 2
            self._pos_y = max_y // 2

        # Occasional gentle direction change so it explores the tank naturally.
        if self._step % 14 == 0:
            self._dir_x = random.choice((-1, 1))
        if self._step % 10 == 0:
            self._dir_y = random.choice((-1, 1))

        if max_x > 0:
            step_x = 2 if max_x >= 16 else 1
            self._pos_x += self._dir_x * step_x
            if self._pos_x >= max_x:
                self._pos_x = max_x
                self._dir_x = -1
            elif self._pos_x <= 0:
                self._pos_x = 0
                self._dir_x = 1
        else:
            self._pos_x = 0

        if max_y > 0 and self._step % 2 == 0:
            self._pos_y += self._dir_y
            if self._pos_y >= max_y:
                self._pos_y = max_y
                self._dir_y = -1
            elif self._pos_y <= 0:
                self._pos_y = 0
                self._dir_y = 1
        elif max_y == 0:
            self._pos_y = 0

    def refresh_view(self) -> None:
        """Redraw the thought bubble, animated axolotl sprite, and stat meters."""
        grid, overlays = self.pet.current_frame(self._step)
        if self._is_roaming() and self.pet.mood is Mood.IDLE:
            # Remove the sky/heart rows (0..5) and right margin (40..43) while roaming,
            # including the 1px bottom tip of the heart when it bobs down onto row 6.
            grid = [row[:40] for row in grid[6:30]]
            grid[0][39] = "."
            overlays = []

        sprite_width = len(grid[0])
        sprite_height = len(grid) // 2
        max_x, max_y = self._arena_bounds(sprite_width, sprite_height)

        keep_spot = self._is_roaming() or (
            self.walk_enabled and self.pet.mood in (Mood.EATING, Mood.HAPPY)
        )
        if keep_spot and (max_x > 0 or max_y > 0):
            if self._pos_x is None or self._pos_y is None:
                self._pos_x = max_x // 2
                self._pos_y = max_y // 2
            pad_left = max(0, min(self._pos_x, max_x))
            pad_top = max(0, min(self._pos_y, max_y))
        else:
            pad_left = max_x // 2
            pad_top = max_y // 2

        sprite = render_half_blocks(
            grid,
            overlays,
            pad_left=pad_left,
            pad_top=pad_top,
        )

        stats = Text()
        stats.append("Happy ", style="#fff0f5")
        stats.append_text(_bar(self.pet.happiness))
        stats.append("  ·  ", style="#585b70")
        stats.append(MOOD_LABELS[self.pet.mood], style="bold #5eead4")
        stats.append("  ·  ", style="#585b70")
        stats.append(" Full ", style="#fff0f5")
        stats.append_text(_bar(self.pet.fullness))

        self.query_one("#pet-art", Static).update(sprite)
        self.query_one("#pet-bubble", Static).update(format_bubble(self.pet.speech))
        self.query_one("#pet-stats", Label).update(stats)
        self.query_one("#walk-toggle", Button).label = (
            "Walk: ON" if self.walk_enabled else "Walk: OFF"
        )

    @on(Button.Pressed, "#pet-action")
    def action_pet(self) -> None:
        """Pet the axolotl to boost happiness and show a new reminder."""
        self.pet.pet()
        self.refresh_view()

    @on(Button.Pressed, "#walk-toggle")
    def toggle_walk(self) -> None:
        """Toggle between automatic roaming and staying still in the center."""
        self.walk_enabled = not self.walk_enabled
        self.refresh_view()

    @on(Button.Pressed, "#rename")
    def ask_name(self) -> None:
        """Open a small modal window so the user can name their axolotl."""
        self.app.push_screen(RenameScreen(self.pet.name), self._apply_name)

    def _apply_name(self, new_name: str | None) -> None:
        if new_name is None:
            return
        self.pet.rename(new_name)
        self.border_title = f"Axolotl · {self.pet.name}"
        self.refresh_view()


class RenameScreen(ModalScreen):
    """Modal dialog for changing the axolotl's name."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, current_name: str):
        super().__init__()
        self._current_name = current_name

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label("Axolotl name")
            yield Input(self._current_name, id="pet-name")
            yield Label("", id="error")
            yield Label("Enter = save    Esc = cancel", classes="hint")

    @on(Input.Submitted)
    def save(self) -> None:
        value = self.query_one("#pet-name", Input).value.strip()
        if not value or len(value) > 20:
            self.query_one("#error", Label).update("Use 1 to 20 characters")
            return
        self.dismiss(value)

    def action_cancel(self) -> None:
        self.dismiss(None)
