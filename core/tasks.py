"""Task data model and JSON persistence, independent of the user interface."""

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from uuid import uuid4

from storage import json_storage

TASKS_FILE = "tasks.json"


def normalize_due_date(value: str | None) -> str:
    """Validate an optional deadline: 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM'."""
    if value is None:
        return ""
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        return ""

    parts = cleaned.split(" ")
    if len(parts) == 1:
        date.fromisoformat(parts[0])
        return parts[0]
    if len(parts) == 2:
        date.fromisoformat(parts[0])
        parsed_time = datetime.strptime(parts[1], "%H:%M")
        return f"{parts[0]} {parsed_time.strftime('%H:%M')}"
    raise ValueError("Use YYYY-MM-DD or YYYY-MM-DD HH:MM")


@dataclass
class Task:
    """A single to-do item, either created locally or imported from Google.

    Using @dataclass generates __init__ and lets asdict() convert a Task
    directly into a dictionary for JSON saving.
    """

    title: str
    due_date: str = ""
    done: bool = False
    source: str = "local"
    rewarded: bool = False
    external_id: str | None = None
    id: str = field(default_factory=lambda: uuid4().hex[:8])

    def __post_init__(self) -> None:
        cleaned_title = self.title.strip()
        if not cleaned_title:
            raise ValueError("Task title cannot be empty")
        self.title = cleaned_title
        self.due_date = normalize_due_date(self.due_date)
        self.done = bool(self.done)
        self.rewarded = bool(self.rewarded)
        self.source = (self.source or "local").strip() or "local"
        if self.external_id is not None:
            self.external_id = str(self.external_id).strip() or None

    def to_dict(self) -> dict:
        """Convert this Task to a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Rebuild a Task from a saved JSON dictionary."""
        return cls(
            id=str(data.get("id") or uuid4().hex[:8]),
            title=str(data.get("title", "")),
            due_date=str(data.get("due_date", "") or ""),
            done=bool(data.get("done", False)),
            source=str(data.get("source", "local") or "local"),
            rewarded=bool(data.get("rewarded", False)),
            external_id=data.get("external_id"),
        )


def load_tasks() -> list[Task]:
    """Load saved tasks from tasks.json, skipping any malformed entries."""
    raw_items = json_storage.load_data(TASKS_FILE, [])
    tasks: list[Task] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        try:
            tasks.append(Task.from_dict(item))
        except ValueError:
            continue
    return tasks


def save_tasks(tasks: list[Task]) -> bool:
    """Save all tasks to tasks.json using asdict()."""
    return json_storage.save_data(TASKS_FILE, [task.to_dict() for task in tasks])


class TaskManager:
    """Manages local and Google-synced tasks and persists every change."""

    def __init__(self, load_saved: bool = True):
        self.tasks: list[Task] = load_tasks() if load_saved else []

    def get(self, task_id: str) -> Task | None:
        """Return the task with the given id, or None if not found."""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def add(
        self,
        title: str,
        due_date: str = "",
        source: str = "local",
        external_id: str | None = None,
    ) -> Task:
        """Create a new task, append it, and save immediately."""
        task = Task(
            title=title,
            due_date=due_date,
            source=source,
            external_id=external_id,
        )
        self.tasks.append(task)
        self.save()
        return task

    def edit(
        self,
        task_id: str,
        title: str | None = None,
        due_date: str | None = None,
    ) -> Task:
        """Update a task's title and/or due date after validating both."""
        task = self.get(task_id)
        if task is None:
            raise KeyError(f"Task not found: {task_id}")

        new_title = task.title if title is None else title.strip()
        if not new_title:
            raise ValueError("Task title cannot be empty")
        new_due = task.due_date if due_date is None else normalize_due_date(due_date)

        task.title = new_title
        task.due_date = new_due
        self.save()
        return task

    def toggle(self, task_id: str) -> bool:
        """Flip a task's done flag and save.

        Returns True only the first time a task is completed, so unchecking
        and re-checking the same task cannot feed the axolotl repeatedly.
        """
        task = self.get(task_id)
        if task is None:
            raise KeyError(f"Task not found: {task_id}")

        task.done = not task.done
        newly_rewarded = False
        if task.done and not task.rewarded:
            task.rewarded = True
            newly_rewarded = True

        self.save()
        return newly_rewarded

    def delete(self, task_id: str) -> bool:
        """Remove a task by id. Return True if a task was deleted."""
        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                self.tasks.pop(index)
                self.save()
                return True
        return False

    def merge_external(self, incoming: list[Task]) -> int:
        """Import tasks from Google Tasks/Calendar without duplicating external_id.

        Returns the number of newly added tasks.
        """
        by_external = {
            task.external_id: task
            for task in self.tasks
            if task.external_id is not None
        }
        added = 0
        changed = False

        for item in incoming:
            if item.external_id and item.external_id in by_external:
                existing = by_external[item.external_id]
                if existing.title != item.title or existing.due_date != item.due_date:
                    existing.title = item.title
                    existing.due_date = item.due_date
                    changed = True
                continue

            self.tasks.append(item)
            if item.external_id:
                by_external[item.external_id] = item
            added += 1
            changed = True

        if changed:
            self.save()
        return added

    def save(self) -> bool:
        """Persist the current task list to tasks.json."""
        return save_tasks(self.tasks)
