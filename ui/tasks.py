"""Tasks panel: scrollable task list, due dates, and keyboard toggle."""

from datetime import date, datetime

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, OptionList
from textual.widgets.option_list import Option

from core.tasks import Task, TaskManager


def format_task_line(task: Task, today: date | None = None) -> Text:
    """Render one task row with checkbox, title, due date, and source tag."""
    current_day = today or date.today()
    line = Text()

    if task.done:
        line.append("[✓] ", style="bold #2dd4bf")
        line.append(task.title, style="strike #c8b6c2")
    else:
        line.append("[ ] ", style="bold #f5a9b8")
        line.append(task.title, style="#fff0f5")

    if task.due_date:
        if " " in task.due_date:
            now_stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            is_overdue = not task.done and task.due_date < now_stamp
        else:
            is_overdue = not task.done and task.due_date < current_day.isoformat()
        due_style = "bold #f9e2af" if is_overdue else "#5eead4"
        line.append(f"  ({task.due_date})", style=due_style)

    if task.source != "local":
        line.append("  [G]", style="#c8b6c2")

    return line


class TaskPanel(Vertical):
    """Displays the to-do list and notifies the app when a task is completed."""

    class Completed(Message):
        """Sent the first time a task is checked off so the axolotl gets fed."""

        def __init__(self, task: Task):
            super().__init__()
            self.task = task

    BINDINGS = [
        Binding("space", "toggle", "Toggle"),
        Binding("n", "add", "New"),
        Binding("e", "edit", "Edit"),
        Binding("d", "delete", "Delete"),
    ]

    def __init__(self, manager: TaskManager):
        super().__init__(id="tasks-panel", classes="panel")
        self.manager = manager

    def compose(self) -> ComposeResult:
        yield Label("No tasks yet — press 'n' to add one!", id="tasks-empty")
        yield OptionList(id="task-list")
        with Horizontal(classes="buttons"):
            yield Button("Toggle", id="task-toggle", compact=True)
            yield Button("New", id="task-add", compact=True)
            yield Button("Edit", id="task-edit", compact=True)
            yield Button("Delete", id="task-delete", compact=True)

    def on_mount(self) -> None:
        self.border_title = "Tasks"
        self.refresh_view()

    def selected_task(self) -> Task | None:
        """Return the currently highlighted task, or None if the list is empty."""
        if not self.manager.tasks:
            return None
        option_list = self.query_one("#task-list", OptionList)
        index = option_list.highlighted
        if index is None or not (0 <= index < len(self.manager.tasks)):
            return None
        return self.manager.tasks[index]

    def refresh_view(self, keep_index: int | None = None) -> None:
        """Rebuild the visible task list while keeping the user's highlight position."""
        option_list = self.query_one("#task-list", OptionList)
        empty_label = self.query_one("#tasks-empty", Label)

        previous = option_list.highlighted if keep_index is None else keep_index
        option_list.clear_options()

        tasks = self.manager.tasks
        empty_label.display = len(tasks) == 0
        option_list.display = len(tasks) > 0

        for task in tasks:
            option_list.add_option(Option(format_task_line(task), id=task.id))

        if tasks:
            target = 0 if previous is None else min(max(0, previous), len(tasks) - 1)
            option_list.highlighted = target

    @on(Button.Pressed, "#task-toggle")
    def action_toggle(self) -> None:
        """Toggle the highlighted task and emit Completed if newly rewarded."""
        task = self.selected_task()
        if task is None:
            return
        newly_rewarded = self.manager.toggle(task.id)
        self.refresh_view()
        if newly_rewarded:
            self.post_message(self.Completed(task))

    @on(Button.Pressed, "#task-add")
    def action_add(self) -> None:
        """Open a modal dialog to create a new task."""
        self.app.push_screen(TaskScreen("New task"), self._apply_add)

    def _apply_add(self, values: tuple[str, str] | None) -> None:
        if values is None:
            return
        title, due_date = values
        self.manager.add(title, due_date=due_date)
        self.refresh_view(keep_index=len(self.manager.tasks) - 1)

    @on(Button.Pressed, "#task-edit")
    def action_edit(self) -> None:
        """Open a modal dialog to edit the currently highlighted task."""
        task = self.selected_task()
        if task is None:
            return
        self._editing_id = task.id
        screen = TaskScreen("Edit task", title=task.title, due_date=task.due_date)
        self.app.push_screen(screen, self._apply_edit)

    def _apply_edit(self, values: tuple[str, str] | None) -> None:
        if values is None:
            return
        title, due_date = values
        self.manager.edit(self._editing_id, title=title, due_date=due_date)
        self.refresh_view()

    @on(Button.Pressed, "#task-delete")
    def action_delete(self) -> None:
        """Delete the currently highlighted task."""
        task = self.selected_task()
        if task is None:
            return
        self.manager.delete(task.id)
        self.refresh_view()


class TaskScreen(ModalScreen):
    """Modal dialog for creating or editing a task with optional date and time."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, heading: str, title: str = "", due_date: str = ""):
        super().__init__()
        self._heading = heading
        self._title = title
        parts = due_date.split(" ", 1) if due_date else [""]
        self._due_day = parts[0]
        self._due_time = parts[1] if len(parts) > 1 else ""

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self._heading)
            yield Label("Title")
            yield Input(self._title, placeholder="e.g. Finish DPP slides", id="task-title")
            yield Label("Due date (optional, YYYY-MM-DD)")
            yield Input(self._due_day, placeholder="2026-12-28", id="task-due")
            yield Label("Due time (optional, HH:MM)")
            yield Input(self._due_time, placeholder="14:30", id="task-time")
            yield Label("", id="error")
            yield Label("Enter = save    Esc = cancel", classes="hint")

    @on(Input.Submitted)
    def save(self) -> None:
        title = self.query_one("#task-title", Input).value
        due_day = self.query_one("#task-due", Input).value.strip()
        due_time = self.query_one("#task-time", Input).value.strip()

        if due_time and not due_day:
            due_day = date.today().isoformat()
        combined = f"{due_day} {due_time}".strip() if due_day else ""

        try:
            # Reuse Task validation so title, date, and time rules live in one place.
            validated = Task(title=title, due_date=combined)
        except ValueError:
            self.query_one("#error", Label).update(
                "Enter a title, YYYY-MM-DD date, and optional HH:MM time"
            )
            return
        self.dismiss((validated.title, validated.due_date))

    def action_cancel(self) -> None:
        self.dismiss(None)
