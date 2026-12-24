"""Tasks panel: scrollable task list, due dates, and keyboard toggle."""

from datetime import date

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Button, Label, OptionList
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
    ]

    def __init__(self, manager: TaskManager):
        super().__init__(id="tasks-panel", classes="panel")
        self.manager = manager

    def compose(self) -> ComposeResult:
        yield Label("No tasks yet — press 'n' to add one!", id="tasks-empty")
        yield OptionList(id="task-list")
        with Horizontal(classes="buttons"):
            yield Button("Toggle", id="task-toggle", compact=True)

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
