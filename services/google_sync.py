"""Import from Google Tasks and Google Calendar (read-only)."""

from datetime import datetime, timedelta, timezone

from core.tasks import Task
from storage import json_storage

# Read-only access: the app cannot change anything in the Google account.
SCOPES = [
    "https://www.googleapis.com/auth/tasks.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",
]
LOGIN_TIMEOUT = 120
CALENDAR_DAYS = 7


class GoogleSyncError(Exception):
    """Any sync problem, with a message the user can understand."""


def fetch_all():
    """Connect to Google and return a list of Task objects.

    This uses the network and can be slow, so it is called from a separate thread.
    """
    try:
        # Imported here, not at the top: the Google libraries are large
        # and are not needed unless the user syncs.
        from googleapiclient.discovery import build
    except ImportError as error:
        raise GoogleSyncError("Google libraries are not installed") from error

    credentials = _get_credentials()
    try:
        tasks_api = build("tasks", "v1", credentials=credentials, cache_discovery=False)
        calendar_api = build(
            "calendar", "v3", credentials=credentials, cache_discovery=False
        )
        return _fetch_tasks(tasks_api) + _fetch_events(calendar_api)
    except Exception as error:
        raise GoogleSyncError("Google is unreachable, working offline") from error


def _get_credentials():
    """Reuse token.json, or open the browser to sign in."""
    from google.auth.exceptions import RefreshError, TransportError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    token_path = json_storage.DATA_DIR / "token.json"
    secrets_path = json_storage.DATA_DIR / "credentials.json"

    credentials = None
    if token_path.exists():
        try:
            credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        except ValueError:
            credentials = None  # corrupted token: sign in again
    if credentials and credentials.valid:
        return credentials

    # The access token expires after about an hour. The refresh token
    # gets a new one without opening the browser again.
    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
            _save_token(token_path, credentials)
            return credentials
        except TransportError as error:
            raise GoogleSyncError("Google is unreachable, working offline") from error
        except RefreshError:
            pass  # access was revoked: continue with a new sign-in

    if not secrets_path.exists():
        raise GoogleSyncError("Setup needed: add credentials.json in ~/.codebuddy")
    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
        # Starts a temporary local server that receives Google's answer.
        credentials = flow.run_local_server(
            port=0, timeout_seconds=LOGIN_TIMEOUT, authorization_prompt_message=""
        )
    except Exception as error:
        raise GoogleSyncError("Google login failed or timed out") from error
    _save_token(token_path, credentials)
    return credentials


def _save_token(path, credentials):
    path.write_text(credentials.to_json(), encoding="utf-8")
    try:
        path.chmod(0o600)  # only the current user can read the token
    except OSError:
        pass


def _read_pages(request_page):
    """Google sends results in pages; keep reading until there are no more."""
    items = []
    token = None
    while True:
        answer = request_page(token)
        items.extend(answer.get("items", []))
        token = answer.get("nextPageToken")
        if not token:
            return items


def _fetch_tasks(api):
    lists = _read_pages(lambda token: api.tasklists().list(pageToken=token).execute())
    result = []
    for task_list in lists:
        items = _read_pages(
            lambda token, list_id=task_list["id"]: api.tasks()
            .list(tasklist=list_id, showCompleted=False, pageToken=token)
            .execute()
        )
        result.extend(task_from_google(item) for item in items)
    return result


def _fetch_events(api):
    now = datetime.now(timezone.utc)
    items = _read_pages(
        lambda token: api.events()
        .list(
            calendarId="primary",
            timeMin=now.isoformat(),
            timeMax=(now + timedelta(days=CALENDAR_DAYS)).isoformat(),
            singleEvents=True,  # recurring events come as separate days
            orderBy="startTime",
            pageToken=token,
        )
        .execute()
    )
    return [task_from_event(item) for item in items]


def task_from_google(item):
    """Turn a Google Tasks item into our Task."""
    due = item.get("due")  # comes as 2026-12-28T00:00:00.000Z
    return Task(
        # Task rejects blank titles, so a missing or blank one gets a default.
        title=(item.get("title") or "").strip() or "(untitled)",
        due_date=due[:10] if due else "",  # Task uses "" for no date
        source="google tasks",
        external_id=f"tasks:{item['id']}",
    )


def task_from_event(item):
    """Turn a Calendar event into our Task."""
    start = item.get("start", {})
    # All-day events have `date`, the others have `dateTime`.
    day = start.get("date") or start.get("dateTime")
    return Task(
        title=(item.get("summary") or "").strip() or "(untitled)",
        due_date=day[:10] if day else "",
        source="calendar",
        external_id=f"calendar:{item['id']}",
    )
