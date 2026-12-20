"""Tests for the JSON storage module."""
from storage import json_storage


def test_saved_data_can_be_loaded(data_dir):
    """Data written with save_data comes back unchanged."""
    # Diacritics check that the file is written and read as UTF-8.
    data = [{"title": "Învăț la DPP", "done": False}]
    assert json_storage.save_data("tasks.json", data)
    assert json_storage.load_data("tasks.json", []) == data

def test_missing_file_returns_default(data_dir):
    """On first launch there is no file yet, so the default is used."""
    # A dict default makes sure the function doesn't always return [].
    assert json_storage.load_data("missing.json", {"a": 1}) == {"a": 1}


def test_corrupted_file_returns_default_and_keeps_backup(data_dir):
    """Invalid JSON does not crash the app and is kept as a .bak file."""
    (data_dir / "tasks.json").write_text("{not json", encoding="utf-8")
    assert json_storage.load_data("tasks.json", []) == []
    assert (data_dir / "tasks.json.bak").read_text(encoding="utf-8") == "{not json"


def test_wrong_type_is_treated_as_corrupted(data_dir):
    """Valid JSON of the wrong type is rejected like a corrupted file."""
    # A dict is valid JSON, but the caller expects a list of tasks.
    json_storage.save_data("tasks.json", {"not": "a list"})
    assert json_storage.load_data("tasks.json", []) == []