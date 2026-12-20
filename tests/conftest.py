import pytest

from storage import json_storage


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """Redirect saved files to a temporary folder during tests."""
    monkeypatch.setattr(json_storage, "DATA_DIR", tmp_path)
    return tmp_path