"""Tests for the Task dataclass and TaskManager logic."""

import pytest

from core.tasks import TASKS_FILE, Task, TaskManager
from storage import json_storage


def test_added_task_persists_across_restarts(data_dir):
    """Tasks added through TaskManager are saved to tasks.json and reloaded."""
    manager = TaskManager()
    created = manager.add("  Finish DPP slides  ", due_date="2026-12-28")

    reloaded = TaskManager()
    assert len(reloaded.tasks) == 1
    assert reloaded.tasks[0] == created
    assert reloaded.tasks[0].title == "Finish DPP slides"
    assert reloaded.tasks[0].due_date == "2026-12-28"
    assert reloaded.tasks[0].source == "local"


@pytest.mark.parametrize("bad_title", ["", "   "])
def test_empty_title_is_rejected(data_dir, bad_title):
    """Blank task titles raise ValueError and are not added."""
    manager = TaskManager()
    with pytest.raises(ValueError):
        manager.add(bad_title)
    assert manager.tasks == []


@pytest.mark.parametrize("bad_date", ["2026-02-30", "28-12-2026", "tomorrow", "2026-12-28 25:00"])
def test_invalid_due_date_is_rejected(data_dir, bad_date):
    """Only empty strings, YYYY-MM-DD, or YYYY-MM-DD HH:MM are accepted."""
    manager = TaskManager()
    with pytest.raises(ValueError):
        manager.add("Submit report", due_date=bad_date)
    assert manager.tasks == []


def test_due_date_supports_optional_time(data_dir):
    """Deadlines can include an HH:MM hour and minute alongside the date."""
    manager = TaskManager()
    task = manager.add("Final presentation", due_date="2026-12-28 9:30")
    assert task.due_date == "2026-12-28 09:30"


def test_edit_updates_task_and_validates_before_changing(data_dir):
    """Valid edits persist; invalid edits keep the old title and due date."""
    manager = TaskManager()
    task = manager.add("Draft README", due_date="2026-12-27")

    with pytest.raises(ValueError):
        manager.edit(task.id, title="Updated README", due_date="not-a-date")
    # The valid title must not have been applied when the date failed.
    assert (task.title, task.due_date) == ("Draft README", "2026-12-27")

    manager.edit(task.id, title="Final README", due_date="2026-12-28")
    reloaded = TaskManager()
    assert (reloaded.tasks[0].title, reloaded.tasks[0].due_date) == (
        "Final README",
        "2026-12-28",
    )


def test_toggle_rewards_only_once(data_dir):
    """Checking and unchecking the same task only feeds the axolotl once."""
    manager = TaskManager()
    task = manager.add("Write unit tests")

    assert manager.toggle(task.id) is True
    assert task.done is True
    assert task.rewarded is True

    # Uncheck, then check again: no second reward.
    assert manager.toggle(task.id) is False
    assert task.done is False
    assert manager.toggle(task.id) is False
    assert task.done is True


def test_delete_removes_task_and_handles_missing_id(data_dir):
    """Deleting removes the task from memory and disk; unknown ids return False."""
    manager = TaskManager()
    first = manager.add("First")
    second = manager.add("Second")

    assert manager.delete("unknown") is False
    assert manager.delete(first.id) is True

    reloaded = TaskManager()
    assert [task.id for task in reloaded.tasks] == [second.id]


def test_merge_external_deduplicates_by_external_id(data_dir):
    """Re-syncing Google items updates changes in place without duplicating."""
    manager = TaskManager()
    google_task = Task(
        title="PCLP3 Demo",
        due_date="2026-12-28",
        source="google_calendar",
        external_id="cal-101",
    )
    assert manager.merge_external([google_task]) == 1
    manager.toggle(manager.tasks[0].id)

    # Sync again with an updated title and one brand-new item.
    updated_same = Task(
        title="PCLP3 Final Demo",
        due_date="2026-12-28",
        source="google_calendar",
        external_id="cal-101",
    )
    brand_new = Task(
        title="Upload archive",
        due_date="2026-12-28",
        source="google_tasks",
        external_id="gt-202",
    )
    assert manager.merge_external([updated_same, brand_new]) == 1
    assert len(manager.tasks) == 2
    assert manager.tasks[0].title == "PCLP3 Final Demo"
    # Local completion and reward state stay preserved after re-sync.
    assert manager.tasks[0].done is True
    assert manager.tasks[0].rewarded is True


def test_load_skips_malformed_entries(data_dir):
    """Corrupted items in tasks.json are skipped instead of crashing startup."""
    json_storage.save_data(
        TASKS_FILE,
        [
            {"title": "Valid task", "due_date": "2026-12-28"},
            {"title": "", "due_date": ""},
            "not-a-dict",
        ],
    )
    manager = TaskManager()
    assert [task.title for task in manager.tasks] == ["Valid task"]
