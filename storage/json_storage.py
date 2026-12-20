"""Save and load data in JSON local files."""

import json
import os
from pathlib import Path

# Data stays in user directory , not repo. 
DATA_DIR = Path.home() / ".codebuddy"
def load_data(filename, default):
    """Return the file's data, or `default` if it is missing or corrupted."""

    path = DATA_DIR / filename
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except OSError:
        return default
    except ValueError:
        _keep_backup(path)
        return default

    if not isinstance(data, type(default)):
        _keep_backup(path)
        return default
    return data

def save_data(filename, data):
    """Write data in file and return false if write fails."""

    path = DATA_DIR / filename
    temporary = path.with_name(path.name + ".tmp")
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        # Write to a temporary file first, then replace the old one.
        # If the app stops halfway, the old data stays intact.
        temporary.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        os.replace(temporary, path)
    except OSError:
        return False
    return True


def _keep_backup(path):
    """Keep the corrupted file with a .bak extension so it can be recovered."""
    try:
        os.replace(path, path.with_name(path.name + ".bak"))
    except OSError:
        pass
