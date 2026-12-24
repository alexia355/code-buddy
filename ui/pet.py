"""Axolotl companion panel: half-block pixel renderer, speech bubble, and 0.5s animation."""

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
    Mood.SLEEPING: "zZz Sleeping",
    Mood.STRESSED: "! High CPU",
}

WALK_OFFSETS = (0, 1, 2, 3, 4, 3, 2, 1)


def render_half_blocks(
    grid: list[list[str]],
    overlays: list[tuple[int, int, str, str]] | None = None,
    pad_left: int = 0,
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
    pad = " " * max(0, pad_left)

    for y in range(0, len(grid), 2):
        line_index = y // 2
        if line_index > 0:
            rendered.append("\n")
        if pad:
            rendered.append(pad)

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
    bubble.append(inner, style="#cdd6f4")
    bubble.append("│\n", style="#f5a9b8")
    bubble.append(f"╰{bar}╯\n", style="#f5a9b8")
    bubble.append(f"{' ' * dot_col}o\n", style="#f5a9b8")
    bubble.append(f"{' ' * (dot_col - 1)}°", style="#f5a9b8")
    return bubble


def _bar(value: int, filled_color: str) -> Text:
    """Draw a compact 5-block Tamagotchi meter (e.g. ■■■■□)."""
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
        # Run animation every 0.5s without blocking keyboard or mouse input.
        self.set_interval(0.5, self._animate)
        self.refresh_view()

    def _animate(self) -> None:
        """Advance the animation frame and companion timers every 0.5 seconds."""
        self.pet.tick(0.5)
        self._step += 1
        self.refresh_view()

    def _walk_offset(self) -> int:
        """Gentle left-right waddle inside the tank when idle or stressed."""
        if not self.walk_enabled:
            return 2
        if self.pet.mood not in (Mood.IDLE, Mood.STRESSED):
            return 2
        return WALK_OFFSETS[self._step % len(WALK_OFFSETS)]

    def refresh_view(self) -> None:
        """Redraw the speech bubble, animated axolotl sprite, and stat meters."""
        grid, overlays = self.pet.current_frame(self._step)
        sprite = render_half_blocks(grid, overlays, pad_left=self._walk_offset())

        stats = Text()
        stats.append("Happy ", style="#cdd6f4")
        stats.append_text(_bar(self.pet.happiness, "#f5a9b8"))
        stats.append(f"   {MOOD_LABELS[self.pet.mood]}   ", style="bold #5eead4")
        stats.append("Full ", style="#cdd6f4")
        stats.append_text(_bar(self.pet.fullness, "#2dd4bf"))

        self.query_one("#pet-bubble", Static).update(format_bubble(self.pet.speech))
        self.query_one("#pet-art", Static).update(sprite)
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
        """Toggle gentle walking inside the tank."""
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
