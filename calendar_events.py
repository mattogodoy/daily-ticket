"""Google Calendar client for daily ticket.

Adapted from /Users/mattog/dev/matto/cal-get/cal_get.py
"""

import os
import pickle
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

# Directory where this script lives (for pickle files)
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


@dataclass
class CalendarData:
    """Structured calendar data for the ticket."""
    work: List[Dict] = field(default_factory=list)
    personal: List[Dict] = field(default_factory=list)
    # Each event dict: {"summary": str, "start_time": str|None, "all_day": bool}


@dataclass
class CalendarError:
    """Returned when calendar fetch fails."""
    message: str


def _get_credentials(token_file: str, account_name: str, client_id: str, client_secret: str, reauth: bool = False):
    """Obtain valid credentials from storage or initiate OAuth flow."""
    token_path = os.path.join(_SCRIPT_DIR, token_file)

    if reauth and os.path.exists(token_path):
        os.remove(token_path)

    creds = None
    if os.path.exists(token_path):
        with open(token_path, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except RefreshError:
                creds = None

        if not creds or not creds.valid:
            if not client_id or not client_secret:
                raise ValueError(f"{account_name} OAuth credentials not set in .env")

            client_config = {
                "installed": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uris": ["http://localhost"],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            }

            flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(token_path, "wb") as f:
            pickle.dump(creds, f)

    return creds


def _fetch_account_events(
    client_id: str,
    client_secret: str,
    calendar_ids: List[str],
    account_type: str,
    token_file: str,
    start_of_day: str,
    end_of_day: str,
    reauth: bool = False,
) -> List[Dict]:
    """Fetch events for one account (work or personal)."""
    creds = _get_credentials(token_file, account_type, client_id, client_secret, reauth)
    service = build("calendar", "v3", credentials=creds)

    events = []
    for calendar_id in calendar_ids:
        try:
            calendar_name = service.calendars().get(calendarId=calendar_id).execute().get("summary", calendar_id)
        except HttpError:
            calendar_name = calendar_id

        result = service.events().list(
            calendarId=calendar_id,
            timeMin=start_of_day,
            timeMax=end_of_day,
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        for event in result.get("items", []):
            summary = event.get("summary", "")
            # Filter: skip "Lunch time"
            if summary == "Lunch time":
                continue
            # Filter: on-call calendars only show user's events
            if "on-call" in calendar_name.lower() and "Matto Godoy" not in summary:
                continue
            # Filter: skip declined events
            attendees = event.get("attendees", [])
            if any(a.get("self") and a.get("responseStatus") == "declined" for a in attendees):
                continue

            event["_account_type"] = account_type
            events.append(event)

    return events


def group_events(all_events: List[Dict]) -> Dict[str, List[Dict]]:
    """Group events by account type, filter, and sort.

    All-day events sort before timed events within each group.
    """
    work = []
    personal = []

    for event in all_events:
        summary = event.get("summary", "No title")
        # Skip "Lunch time" (may not be tagged yet if called directly)
        if summary == "Lunch time":
            continue

        start = event.get("start", {})
        all_day = "date" in start and "dateTime" not in start

        if all_day:
            start_time = None
            sort_key = ""  # sorts before any time string
        else:
            start_time = start.get("dateTime", "")
            sort_key = start_time

        parsed = {
            "summary": summary,
            "start_time": start_time,
            "all_day": all_day,
            "_sort_key": sort_key,
        }

        account_type = event.get("_account_type", "Work")
        if account_type == "Personal":
            personal.append(parsed)
        else:
            work.append(parsed)

    work.sort(key=lambda e: e["_sort_key"])
    personal.sort(key=lambda e: e["_sort_key"])

    return {"work": work, "personal": personal}


def fetch_events(env_config: dict, reauth: bool = False) -> CalendarData | CalendarError:
    """Fetch today's events from all configured Google Calendars.

    Args:
        env_config: Dict with keys from .env (WORK_CLIENT_ID, etc.)
        reauth: If True, delete token files and re-authenticate.

    Returns:
        CalendarData with grouped events, or CalendarError on failure.
    """
    try:
        now = datetime.now().astimezone()
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        end_of_day = now.replace(hour=23, minute=59, second=59, microsecond=0).isoformat()

        all_events = []

        # Work calendars
        work_cal_ids = [c.strip() for c in env_config.get("WORK_CALENDAR_IDS", "primary").split(",") if c.strip()]
        work_events = _fetch_account_events(
            client_id=env_config.get("WORK_CLIENT_ID", ""),
            client_secret=env_config.get("WORK_CLIENT_SECRET", ""),
            calendar_ids=work_cal_ids,
            account_type="Work",
            token_file="token_work.pickle",
            start_of_day=start_of_day,
            end_of_day=end_of_day,
            reauth=reauth,
        )
        all_events.extend(work_events)

        # Personal calendars (if enabled)
        if env_config.get("ENABLE_PERSONAL_CALENDAR", "false").lower() == "true":
            personal_cal_ids = [c.strip() for c in env_config.get("PERSONAL_CALENDAR_IDS", "primary").split(",") if c.strip()]
            personal_events = _fetch_account_events(
                client_id=env_config.get("PERSONAL_CLIENT_ID", ""),
                client_secret=env_config.get("PERSONAL_CLIENT_SECRET", ""),
                calendar_ids=personal_cal_ids,
                account_type="Personal",
                token_file="token_personal.pickle",
                start_of_day=start_of_day,
                end_of_day=end_of_day,
                reauth=reauth,
            )
            all_events.extend(personal_events)

        grouped = group_events(all_events)
        return CalendarData(work=grouped["work"], personal=grouped["personal"])

    except RefreshError:
        return CalendarError(message="Calendar auth required")
    except ValueError as e:
        return CalendarError(message=str(e))
    except Exception as e:
        return CalendarError(message=f"Calendar error: {e}")
