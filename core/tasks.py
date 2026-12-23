"""Task data model and JSON persistence, independent of the user interface."""

from dataclasses import asdict, dataclass, field
from datetime import date
from uuid import uuid4

from storage import json_storage

TASKS_FILE = "tasks.json"


def normalize_due_date(value: str | None) -> str:
    """Validate and normalize an optional YYYY-MM-DD due date string."""
    if value is None:
        return ""
    cleaned = value.strip()
    if not cleaned:
        return ""
    # Raises ValueError for invalid calendar dates (e.g. 2026-02-30).
    date.fromisoformat(cleaned)
    return cleaned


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
