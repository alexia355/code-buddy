"""Tests for Google sync, without connecting to Google."""

import pytest

from services import google_sync


def test_google_task_is_converted():
    """A Google Tasks item becomes a Task with a short date and a source."""
    task = google_sync.task_from_google(
        {"id": "1", "title": "Homework", "due": "2026-12-28T00:00:00.000Z"}
    )
    assert (task.title, task.due_date) == ("Homework", "2026-12-28")
    assert (task.source, task.external_id) == ("google tasks", "tasks:1")


def test_events_with_and_without_hour_are_converted():
    """Timed and all-day events both get a date, and a missing title has a default."""
    lecture = google_sync.task_from_event(
        {"id": "2", "summary": "DPP", "start": {"dateTime": "2026-12-17T10:00:00+02:00"}}
    )
    holiday = google_sync.task_from_event({"id": "3", "start": {"date": "2026-12-25"}})
    assert (lecture.title, lecture.due_date) == ("DPP", "2026-12-17")
    assert (holiday.title, holiday.due_date) == ("(untitled)", "2026-12-25")


def test_blank_title_gets_a_default():
    """A title made only of spaces does not break the import."""
    task = google_sync.task_from_google({"id": "4", "title": "   "})
    assert task.title == "(untitled)"
    assert task.due_date == ""


def test_all_pages_are_read():
    """Results spread over several pages are joined into one list."""
    pages = {None: {"items": [1, 2], "nextPageToken": "next"}, "next": {"items": [3]}}
    assert google_sync._read_pages(lambda token: pages[token]) == [1, 2, 3]


def test_missing_credentials_give_a_clear_error(data_dir):
    """Without credentials.json the user gets a clear message, not a crash."""
    with pytest.raises(google_sync.GoogleSyncError, match="credentials.json"):
        google_sync.fetch_all()