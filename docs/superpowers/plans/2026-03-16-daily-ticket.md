# Daily Ticket Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python app that prints a daily morning summary (weather, calendar events, pending tasks) to a POS-58 thermal printer.

**Architecture:** Single Python project with four modules (weather, calendar, tasks, printer) orchestrated by a main script. Each data module returns structured data or an error object. The printer module renders all sections into one ticket. Adapts existing working code from `cal-get` and `pos-58` projects.

**Tech Stack:** Python 3, python-escpos (USB printer), google-auth/google-api-python-client (Calendar), requests (Vikunja + Open-Meteo), python-dotenv

**Spec:** `docs/superpowers/specs/2026-03-16-daily-ticket-design.md`

---

## Chunk 1: Project Setup + Weather Module

### Task 1: Project scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `config.ini.example`

- [ ] **Step 1: Create requirements.txt**

```
python-escpos>=3.0
google-auth>=2.28.0
google-auth-oauthlib>=1.2.0
google-auth-httplib2>=0.2.0
google-api-python-client>=2.117.0
python-dotenv>=1.0.1
requests>=2.31.0
pyusb>=1.2.1
```

- [ ] **Step 2: Create config.ini.example**

```ini
[printer]
vendor_id = 0x28e9
product_id = 0x0289

[vikunja]
url = https://vikunja.example.com
api_token = YOUR_API_TOKEN
project_name = Daily tasks

[weather]
latitude = 40.4168
longitude = -3.7038
city_name = Madrid
timezone = Europe/Madrid
```

- [ ] **Step 3: Create .env.example**

```
WORK_CLIENT_ID=your_work_client_id
WORK_CLIENT_SECRET=your_work_client_secret
WORK_CALENDAR_IDS=primary
ENABLE_PERSONAL_CALENDAR=true
PERSONAL_CLIENT_ID=your_personal_client_id
PERSONAL_CLIENT_SECRET=your_personal_client_secret
PERSONAL_CALENDAR_IDS=primary
```

- [ ] **Step 4: Create venv and install dependencies**

```bash
cd /Users/mattog/dev/matto/daily-ticket
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

- [ ] **Step 5: Create .gitignore and tests directory**

```
venv/
__pycache__/
*.pickle
.env
config.ini
.superpowers/
```

Also create empty `tests/__init__.py`:

```bash
mkdir -p tests
touch tests/__init__.py
```

- [ ] **Step 6: Commit**

```bash
git init
git add requirements.txt config.ini.example .env.example .gitignore tests/__init__.py
git commit -m "feat: project scaffolding with dependencies and config examples"
```

---

### Task 2: Weather module — WMO code mapping

**Files:**
- Create: `weather.py`
- Create: `tests/test_weather.py`

- [ ] **Step 1: Write test for WMO weather code mapping**

```python
# tests/test_weather.py
from weather import wmo_to_weather

def test_clear_sky():
    emoji, text = wmo_to_weather(0)
    assert emoji == "☀"
    assert text == "Clear"

def test_partly_cloudy():
    emoji, text = wmo_to_weather(2)
    assert emoji == "🌤"
    assert text == "Pt.Cloudy"

def test_overcast():
    emoji, text = wmo_to_weather(3)
    assert emoji == "⛅"
    assert text == "Cloudy"

def test_rain():
    emoji, text = wmo_to_weather(61)
    assert emoji == "🌧"
    assert text == "Rain"

def test_snow():
    emoji, text = wmo_to_weather(71)
    assert emoji == "🌨"
    assert text == "Snow"

def test_thunderstorm():
    emoji, text = wmo_to_weather(95)
    assert emoji == "⛈"
    assert text == "T-Storm"

def test_fog():
    emoji, text = wmo_to_weather(45)
    assert emoji == "🌫"
    assert text == "Fog"

def test_unknown_code():
    emoji, text = wmo_to_weather(999)
    assert emoji == "?"
    assert text == "Unknown"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /Users/mattog/dev/matto/daily-ticket
source venv/bin/activate
python -m pytest tests/test_weather.py -v
```

Expected: FAIL — `weather` module does not exist yet.

- [ ] **Step 3: Implement WMO mapping in weather.py**

```python
# weather.py
"""Open-Meteo weather client for daily ticket."""

import requests
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from datetime import datetime


# WMO Weather interpretation codes (WW)
# https://open-meteo.com/en/docs
WMO_CODES = {
    0: ("☀", "Clear"),
    1: ("☀", "Sunny"),
    2: ("🌤", "Pt.Cloudy"),
    3: ("⛅", "Cloudy"),
    45: ("🌫", "Fog"),
    48: ("🌫", "Fog"),
    51: ("🌧", "Drizzle"),
    53: ("🌧", "Drizzle"),
    55: ("🌧", "Drizzle"),
    56: ("🌧", "Fz.Drizl"),
    57: ("🌧", "Fz.Drizl"),
    61: ("🌧", "Rain"),
    63: ("🌧", "Rain"),
    65: ("🌧", "Hvy Rain"),
    66: ("🌧", "Fz.Rain"),
    67: ("🌧", "Fz.Rain"),
    71: ("🌨", "Snow"),
    73: ("🌨", "Snow"),
    75: ("🌨", "Hvy Snow"),
    77: ("🌨", "Snow Grn"),
    80: ("🌧", "Showers"),
    81: ("🌧", "Showers"),
    82: ("🌧", "Hvy Shwr"),
    85: ("🌨", "Snw Shwr"),
    86: ("🌨", "Snw Shwr"),
    95: ("⛈", "T-Storm"),
    96: ("⛈", "T-Storm"),
    99: ("⛈", "T-Storm"),
}


def wmo_to_weather(code: int) -> Tuple[str, str]:
    """Convert WMO weather code to (emoji, short_text)."""
    return WMO_CODES.get(code, ("?", "Unknown"))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_weather.py -v
```

Expected: All 8 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add weather.py tests/test_weather.py
git commit -m "feat: weather module with WMO code-to-emoji mapping"
```

---

### Task 3: Weather module — API client and data structures

**Files:**
- Modify: `weather.py`
- Modify: `tests/test_weather.py`

- [ ] **Step 1: Write test for fetch_weather with mocked API response**

Append to `tests/test_weather.py`:

```python
from unittest.mock import patch, MagicMock
from weather import fetch_weather, WeatherData, WeatherError

MOCK_API_RESPONSE = {
    "current": {
        "temperature_2m": 18.5,
        "relative_humidity_2m": 45,
        "wind_speed_10m": 12.3,
        "apparent_temperature": 20.1,
        "weather_code": 0
    },
    "daily": {
        "time": ["2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19",
                 "2026-03-20", "2026-03-21", "2026-03-22"],
        "temperature_2m_max": [22.0, 20.0, 17.0, 19.0, 23.0, 24.0, 21.0],
        "temperature_2m_min": [14.0, 13.0, 11.0, 12.0, 15.0, 16.0, 14.0],
        "weather_code": [0, 2, 61, 3, 0, 0, 2],
        "precipitation_probability_max": [0, 10, 80, 30, 5, 0, 15]
    }
}


@patch("weather.requests.get")
def test_fetch_weather_success(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = MOCK_API_RESPONSE
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response

    result = fetch_weather(40.4168, -3.7038, "Europe/Madrid")

    assert isinstance(result, WeatherData)
    assert result.current_temp == 18.5
    assert result.current_humidity == 45
    assert result.current_wind == 12.3
    assert result.current_feels_like == 20.1
    assert result.current_emoji == "☀"
    assert result.current_condition == "Clear"
    assert result.today_min == 14.0
    assert result.today_max == 22.0
    assert result.today_rain_pct == 0
    assert len(result.forecast) == 6  # remaining 6 days
    assert result.forecast[0]["day"] == "Tue"
    assert result.forecast[0]["min"] == 13.0
    assert result.forecast[0]["max"] == 20.0
    assert result.forecast[0]["emoji"] == "🌤"
    assert result.forecast[0]["rain_pct"] == 10


@patch("weather.requests.get")
def test_fetch_weather_api_failure(mock_get):
    mock_get.side_effect = requests.exceptions.ConnectionError("unreachable")

    result = fetch_weather(40.4168, -3.7038, "Europe/Madrid")

    assert isinstance(result, WeatherError)
    assert "unreachable" in result.message.lower() or "error" in result.message.lower()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_weather.py::test_fetch_weather_success -v
```

Expected: FAIL — `WeatherData`, `WeatherError`, and `fetch_weather` not yet defined.

- [ ] **Step 3: Implement data structures and fetch_weather**

Add to `weather.py` (after the existing code):

```python
@dataclass
class WeatherData:
    """Structured weather data for the ticket."""
    current_temp: float
    current_humidity: int
    current_wind: float
    current_feels_like: float
    current_emoji: str
    current_condition: str
    today_min: float
    today_max: float
    today_rain_pct: int
    forecast: List[dict] = field(default_factory=list)
    # Each forecast dict: {"day": "Tue", "min": 13.0, "max": 20.0, "emoji": "🌤", "rain_pct": 10}


@dataclass
class WeatherError:
    """Returned when weather fetch fails."""
    message: str


def fetch_weather(lat: float, lon: float, timezone: str = "Europe/Madrid") -> WeatherData | WeatherError:
    """Fetch 7-day weather from Open-Meteo API."""
    try:
        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "timezone": timezone,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,apparent_temperature,weather_code",
                "daily": "temperature_2m_max,temperature_2m_min,weather_code,precipitation_probability_max",
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        current = data["current"]
        daily = data["daily"]

        current_code = current["weather_code"]
        current_emoji, current_condition = wmo_to_weather(current_code)

        # Build 6-day forecast (skip today = index 0)
        forecast = []
        for i in range(1, 7):
            date = datetime.strptime(daily["time"][i], "%Y-%m-%d")
            day_emoji, _ = wmo_to_weather(daily["weather_code"][i])
            forecast.append({
                "day": date.strftime("%a"),
                "min": daily["temperature_2m_min"][i],
                "max": daily["temperature_2m_max"][i],
                "emoji": day_emoji,
                "rain_pct": daily["precipitation_probability_max"][i],
            })

        return WeatherData(
            current_temp=current["temperature_2m"],
            current_humidity=current["relative_humidity_2m"],
            current_wind=current["wind_speed_10m"],
            current_feels_like=current["apparent_temperature"],
            current_emoji=current_emoji,
            current_condition=current_condition,
            today_min=daily["temperature_2m_min"][0],
            today_max=daily["temperature_2m_max"][0],
            today_rain_pct=daily["precipitation_probability_max"][0],
            forecast=forecast,
        )

    except Exception as e:
        return WeatherError(message=f"Could not fetch weather: {e}")
```

- [ ] **Step 4: Run all weather tests**

```bash
python -m pytest tests/test_weather.py -v
```

Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add weather.py tests/test_weather.py
git commit -m "feat: weather API client with Open-Meteo integration"
```

---

## Chunk 2: Tasks Module (Vikunja)

### Task 4: Vikunja client adapted from pos-58

**Files:**
- Create: `tasks.py`
- Create: `tests/test_tasks.py`

Reference: `/Users/mattog/dev/matto/pos-58/print_tasks.py` — `VikunjaClient` class (lines 17-86).

- [ ] **Step 1: Write test for fetch_tasks**

```python
# tests/test_tasks.py
from unittest.mock import patch, MagicMock
from tasks import fetch_tasks, TaskData, TaskError

MOCK_PROJECTS = [
    {"id": 1, "title": "Daily tasks"},
    {"id": 2, "title": "Other project"}
]

MOCK_TASKS = [
    {"title": "Buy groceries", "done": False, "priority": 0, "description": "", "created": "2026-03-14T10:00:00Z"},
    {"title": "Fix deploy pipeline", "done": False, "priority": 5, "description": "Blocking release since Friday", "created": "2026-03-15T08:00:00Z"},
    {"title": "Completed task", "done": True, "priority": 1, "description": "", "created": "2026-03-13T10:00:00Z"},
    {"title": "Review PR #342", "done": False, "priority": 2, "description": "Auth refactor from Carlos", "created": "2026-03-15T09:00:00Z"},
]


@patch("tasks.requests.get")
def test_fetch_tasks_success(mock_get):
    def side_effect(url, **kwargs):
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if "/projects" in url and "/tasks" not in url:
            resp.json.return_value = MOCK_PROJECTS
        else:
            resp.json.return_value = MOCK_TASKS
        return resp

    mock_get.side_effect = side_effect

    result = fetch_tasks("https://vikunja.example.com", "test-token", "Daily tasks")

    assert isinstance(result, TaskData)
    assert len(result.tasks) == 3  # excludes completed task
    # Sorted by priority desc: Fix deploy (5), Review PR (2), Buy groceries (0)
    assert result.tasks[0]["title"] == "Fix deploy pipeline"
    assert result.tasks[1]["title"] == "Review PR #342"
    assert result.tasks[2]["title"] == "Buy groceries"


@patch("tasks.requests.get")
def test_fetch_tasks_project_not_found(mock_get):
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.json.return_value = MOCK_PROJECTS
    mock_get.return_value = resp

    result = fetch_tasks("https://vikunja.example.com", "test-token", "Nonexistent")

    assert isinstance(result, TaskError)
    assert "not found" in result.message.lower()


@patch("tasks.requests.get")
def test_fetch_tasks_connection_error(mock_get):
    mock_get.side_effect = Exception("Connection refused")

    result = fetch_tasks("https://vikunja.example.com", "test-token", "Daily tasks")

    assert isinstance(result, TaskError)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_tasks.py -v
```

Expected: FAIL — `tasks` module does not exist.

- [ ] **Step 3: Implement tasks.py**

Adapt the `VikunjaClient` from `/Users/mattog/dev/matto/pos-58/print_tasks.py` (lines 17-86), wrapping it in a single `fetch_tasks` function that returns structured data:

```python
# tasks.py
"""Vikunja task client for daily ticket."""

import requests
from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class TaskData:
    """Structured task data for the ticket."""
    tasks: List[Dict] = field(default_factory=list)
    # Each task dict has: title, priority, description


@dataclass
class TaskError:
    """Returned when task fetch fails."""
    message: str


def fetch_tasks(base_url: str, api_token: str, project_name: str) -> TaskData | TaskError:
    """Fetch pending tasks from Vikunja API.

    Adapted from /Users/mattog/dev/matto/pos-58/print_tasks.py VikunjaClient class.
    """
    base_url = base_url.rstrip("/")
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }

    try:
        # Find project by name
        resp = requests.get(f"{base_url}/api/v1/projects", headers=headers, timeout=10)
        resp.raise_for_status()
        projects = resp.json()

        project_id = None
        for project in projects:
            if project.get("title", "").lower() == project_name.lower():
                project_id = project.get("id")
                break

        if project_id is None:
            return TaskError(message=f"Project '{project_name}' not found")

        # Fetch tasks
        resp = requests.get(
            f"{base_url}/api/v1/projects/{project_id}/tasks",
            headers=headers,
            timeout=10,
        )
        resp.raise_for_status()
        all_tasks = resp.json()

        # Filter pending, sort by priority desc then created asc
        pending = [t for t in all_tasks if not t.get("done", False)]
        pending.sort(key=lambda x: (-x.get("priority", 0), x.get("created", "")))

        return TaskData(tasks=pending)

    except Exception as e:
        return TaskError(message=f"Could not reach Vikunja: {e}")
```

- [ ] **Step 4: Run tests**

```bash
python -m pytest tests/test_tasks.py -v
```

Expected: All 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add tasks.py tests/test_tasks.py
git commit -m "feat: Vikunja task client adapted from pos-58"
```

---

## Chunk 3: Calendar Module

### Task 5: Calendar events module adapted from cal-get

**Files:**
- Create: `calendar_events.py`
- Create: `tests/test_calendar_events.py`

Reference: `/Users/mattog/dev/matto/cal-get/cal_get.py` — full file (lines 1-271).

- [ ] **Step 1: Write test for fetch_events**

```python
# tests/test_calendar_events.py
from unittest.mock import patch, MagicMock
from calendar_events import fetch_events, CalendarData, CalendarError

MOCK_WORK_EVENTS = [
    {
        "summary": "Team standup",
        "start": {"dateTime": "2026-03-16T09:00:00+01:00"},
        "end": {"dateTime": "2026-03-16T09:30:00+01:00"},
        "attendees": [],
    },
    {
        "summary": "Sprint planning",
        "start": {"dateTime": "2026-03-16T14:00:00+01:00"},
        "end": {"dateTime": "2026-03-16T15:00:00+01:00"},
        "attendees": [],
    },
    {
        "summary": "Lunch time",
        "start": {"dateTime": "2026-03-16T12:00:00+01:00"},
        "end": {"dateTime": "2026-03-16T13:00:00+01:00"},
        "attendees": [],
    },
]

MOCK_PERSONAL_EVENTS = [
    {
        "summary": "Dentist",
        "start": {"dateTime": "2026-03-16T12:30:00+01:00"},
        "end": {"dateTime": "2026-03-16T13:30:00+01:00"},
        "attendees": [],
    },
    {
        "summary": "Company offsite",
        "start": {"date": "2026-03-16"},
        "end": {"date": "2026-03-17"},
        "attendees": [],
    },
]


def test_group_events_and_filter():
    """Test that events are grouped by type, filtered, and all-day events handled."""
    work_events = [e.copy() for e in MOCK_WORK_EVENTS]
    personal_events = [e.copy() for e in MOCK_PERSONAL_EVENTS]

    # Tag events as fetch_events would
    for e in work_events:
        e["_account_type"] = "Work"
    for e in personal_events:
        e["_account_type"] = "Personal"

    from calendar_events import group_events
    grouped = group_events(work_events + personal_events)

    # "Lunch time" should be filtered out
    assert len(grouped["work"]) == 2
    assert len(grouped["personal"]) == 2

    # All-day events should sort before timed events within their group
    personal_summaries = [e["summary"] for e in grouped["personal"]]
    assert personal_summaries[0] == "Company offsite"  # all-day first
    assert personal_summaries[1] == "Dentist"


def test_calendar_error_structure():
    error = CalendarError(message="Auth required")
    assert error.message == "Auth required"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_calendar_events.py -v
```

Expected: FAIL — `calendar_events` module does not exist.

- [ ] **Step 3: Implement calendar_events.py**

Adapt from `/Users/mattog/dev/matto/cal-get/cal_get.py`. The key changes are:
- Wrap in `fetch_events()` that returns `CalendarData | CalendarError`
- Add `group_events()` to separate work/personal and sort (all-day first, then chronological)
- Accept a `reauth` flag to delete pickle files
- Token pickle files stored in same directory as script

```python
# calendar_events.py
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
        now = datetime.now()
        start_of_day = datetime(now.year, now.month, now.day, 0, 0, 0).isoformat() + "Z"
        end_of_day = datetime(now.year, now.month, now.day, 23, 59, 59).isoformat() + "Z"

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
```

- [ ] **Step 4: Run tests**

```bash
python -m pytest tests/test_calendar_events.py -v
```

Expected: All tests PASS.

- [ ] **Step 5: Commit**

```bash
git add calendar_events.py tests/test_calendar_events.py
git commit -m "feat: calendar events module adapted from cal-get"
```

---

## Chunk 4: Printer Module

### Task 6: Printer module — text rendering

**Files:**
- Create: `printer.py`
- Create: `tests/test_printer.py`

This is the core layout engine. We test the text rendering separately from the USB printer connection.

- [ ] **Step 1: Write test for render_ticket (text output)**

```python
# tests/test_printer.py
from weather import WeatherData
from tasks import TaskData
from calendar_events import CalendarData
from printer import render_ticket

SAMPLE_WEATHER = WeatherData(
    current_temp=18.5,
    current_humidity=45,
    current_wind=12,
    current_feels_like=20,
    current_emoji="☀",
    current_condition="Sunny",
    today_min=14,
    today_max=22,
    today_rain_pct=0,
    forecast=[
        {"day": "Tue", "min": 13, "max": 20, "emoji": "🌤", "rain_pct": 10},
        {"day": "Wed", "min": 11, "max": 17, "emoji": "🌧", "rain_pct": 80},
        {"day": "Thu", "min": 12, "max": 19, "emoji": "⛅", "rain_pct": 30},
        {"day": "Fri", "min": 15, "max": 23, "emoji": "☀", "rain_pct": 5},
        {"day": "Sat", "min": 16, "max": 24, "emoji": "☀", "rain_pct": 0},
        {"day": "Sun", "min": 14, "max": 21, "emoji": "🌤", "rain_pct": 15},
    ],
)

SAMPLE_EVENTS = CalendarData(
    work=[
        {"summary": "Team standup", "start_time": "2026-03-16T09:00:00+01:00", "all_day": False, "_sort_key": "2026-03-16T09:00:00+01:00"},
        {"summary": "Sprint planning", "start_time": "2026-03-16T14:00:00+01:00", "all_day": False, "_sort_key": "2026-03-16T14:00:00+01:00"},
    ],
    personal=[
        {"summary": "Company offsite", "start_time": None, "all_day": True, "_sort_key": ""},
        {"summary": "Dentist", "start_time": "2026-03-16T12:30:00+01:00", "all_day": False, "_sort_key": "2026-03-16T12:30:00+01:00"},
    ],
)

SAMPLE_TASKS = TaskData(tasks=[
    {"title": "Fix deploy pipeline", "priority": 5, "description": "Blocking release since Friday"},
    {"title": "Review PR #342", "priority": 2, "description": "Auth refactor from Carlos"},
    {"title": "Buy groceries", "priority": 0, "description": ""},
])


def test_render_ticket_contains_all_sections():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "GOOD MORNING, MATTO" in text
    assert "WEATHER MADRID" in text
    assert "TODAY'S EVENTS" in text
    assert "PENDING TASKS" in text


def test_render_ticket_weather_section():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "14°/22°C" in text  # min/max
    assert "Rain: 0%" in text
    assert "Feels like:" in text


def test_render_ticket_events_grouped():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "-- Work" in text
    assert "-- Personal" in text
    assert "09:00" in text
    assert "All day" in text
    assert "Company offsite" in text


def test_render_ticket_tasks_no_numbers():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "[ ] !!! Fix deploy pipeline" in text  # high priority
    assert "[ ] !  Review PR #342" in text        # medium priority
    assert "[ ] Buy groceries" in text             # no priority
    assert "3 tasks pending" in text
    # Should NOT have "1." numbering
    assert "[ ] 1." not in text


def test_render_ticket_no_events():
    empty_events = CalendarData(work=[], personal=[])
    lines = render_ticket(SAMPLE_WEATHER, empty_events, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "No events today" in text
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_printer.py -v
```

Expected: FAIL — `printer` module and `render_ticket` don't exist.

- [ ] **Step 3: Implement printer.py with render_ticket**

```python
# printer.py
"""POS-58 thermal printer layout and connection for daily ticket."""

from datetime import datetime
from typing import List, Optional

from weather import WeatherData, WeatherError
from tasks import TaskData, TaskError
from calendar_events import CalendarData, CalendarError

WIDTH = 32


def _center(text: str) -> str:
    return text.center(WIDTH)


def _wrap_text(text: str, width: int) -> List[str]:
    """Wrap text to width, breaking on word boundaries."""
    words = text.split()
    lines = []
    current_line = []
    current_length = 0

    for word in words:
        word_length = len(word)
        if current_length + word_length + len(current_line) <= width:
            current_line.append(word)
            current_length += word_length
        else:
            if current_line:
                lines.append(" ".join(current_line))
            current_line = [word]
            current_length = word_length

    if current_line:
        lines.append(" ".join(current_line))

    return lines


def _render_header(lines: List[str]):
    """Render the greeting header with box and date."""
    lines.append("  ╔════════════════════════════╗")
    lines.append("  ║    GOOD MORNING, MATTO     ║")
    lines.append("  ╚════════════════════════════╝")
    now = datetime.now()
    date_str = now.strftime("%A, %d %B %Y")
    lines.append(_center(date_str))
    lines.append("")


def _render_weather(lines: List[str], weather, city_name: str):
    """Render weather section."""
    lines.append("=" * WIDTH)
    lines.append(_center(f"WEATHER {city_name.upper()}"))
    lines.append("=" * WIDTH)

    if isinstance(weather, WeatherError):
        lines.append(f" ⚠ {weather.message}")
        lines.append("=" * WIDTH)
        return

    lines.append(f"  TODAY: {weather.current_emoji} {weather.current_condition}  {weather.today_min:.0f}°/{weather.today_max:.0f}°C")
    lines.append(f"  Feels like: {weather.current_feels_like:.0f}°C")
    lines.append(f"  Humidity: {weather.current_humidity}%  Wind: {weather.current_wind:.0f}km/h")
    lines.append(f"  Rain: {weather.today_rain_pct}%")
    lines.append("-" * WIDTH)

    for day in weather.forecast:
        rain_str = f"{day['rain_pct']}%".rjust(4)
        lines.append(f" {day['day']}  {day['emoji']}  {day['min']:.0f}°/{day['max']:.0f}°  ☂ {rain_str}")

    lines.append("=" * WIDTH)


def _render_events(lines: List[str], events):
    """Render calendar events section."""
    lines.append("")
    lines.append("=" * WIDTH)
    lines.append(_center("TODAY'S EVENTS"))
    lines.append("=" * WIDTH)

    if isinstance(events, CalendarError):
        if "auth" in events.message.lower():
            lines.append(" ⚠ Calendar auth required")
            lines.append("   Run: python3 daily_ticket.py")
            lines.append("   --reauth")
        else:
            lines.append(f" ⚠ {events.message}")
        lines.append("=" * WIDTH)
        return

    if not events.work and not events.personal:
        lines.append(_center("No events today"))
        lines.append("=" * WIDTH)
        return

    if events.work:
        lines.append("-- Work " + "-" * (WIDTH - 8))
        for event in events.work:
            if event["all_day"]:
                lines.append(f" All day  {event['summary']}")
            else:
                time_str = datetime.fromisoformat(event["start_time"]).strftime("%H:%M")
                lines.append(f" {time_str}  {event['summary']}")

    if events.personal:
        lines.append("-- Personal " + "-" * (WIDTH - 12))
        for event in events.personal:
            if event["all_day"]:
                lines.append(f" All day  {event['summary']}")
            else:
                time_str = datetime.fromisoformat(event["start_time"]).strftime("%H:%M")
                lines.append(f" {time_str}  {event['summary']}")

    lines.append("=" * WIDTH)


def _render_tasks(lines: List[str], tasks):
    """Render pending tasks section."""
    lines.append("")
    lines.append("=" * WIDTH)
    lines.append(_center("PENDING TASKS"))
    lines.append("=" * WIDTH)

    if isinstance(tasks, TaskError):
        lines.append(f" ⚠ {tasks.message}")
        lines.append("=" * WIDTH)
        return

    if not tasks.tasks:
        lines.append(_center("No pending tasks"))
        lines.append("=" * WIDTH)
        return

    for task in tasks.tasks:
        title = task.get("title", "Untitled")
        priority = task.get("priority", 0)

        if priority >= 4:
            lines.append(f"[ ] !!! {title}")
        elif priority > 0:
            lines.append(f"[ ] !  {title}")
        else:
            lines.append(f"[ ] {title}")

        description = task.get("description", "").strip()
        if description:
            desc_lines = _wrap_text(description, WIDTH - 4)  # 28 chars
            for line in desc_lines[:2]:
                lines.append(f"    {line}")

        lines.append("")

    lines.append("-" * WIDTH)
    count = len(tasks.tasks)
    lines.append(_center(f"{count} task{'s' if count != 1 else ''} pending"))
    lines.append("=" * WIDTH)


def render_ticket(weather, events, tasks, city_name: str) -> List[str]:
    """Render the complete ticket as a list of text lines."""
    lines = []
    _render_header(lines)
    _render_weather(lines, weather, city_name)
    _render_events(lines, events)
    _render_tasks(lines, tasks)
    return lines


def print_ticket(weather, events, tasks, city_name: str, vendor_id: int, product_id: int):
    """Print the ticket to the POS-58 thermal printer via USB."""
    from escpos.printer import Usb

    printer = Usb(vendor_id, product_id)
    lines = render_ticket(weather, events, tasks, city_name)

    printer.set(align="left")
    for line in lines:
        printer.text(line + "\n")

    printer.cut()


def print_to_stdout(weather, events, tasks, city_name: str):
    """Print the ticket to stdout (for testing without printer)."""
    lines = render_ticket(weather, events, tasks, city_name)
    for line in lines:
        print(line)
```

- [ ] **Step 4: Run tests**

```bash
python -m pytest tests/test_printer.py -v
```

Expected: All 5 tests PASS.

- [ ] **Step 5: Write tests for error rendering**

Append to `tests/test_printer.py`:

```python
from weather import WeatherError
from tasks import TaskError
from calendar_events import CalendarError


def test_render_ticket_weather_error():
    error = WeatherError(message="Could not fetch weather")
    lines = render_ticket(error, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)
    assert "⚠" in text
    assert "Could not fetch weather" in text
    assert "TODAY'S EVENTS" in text  # other sections still render


def test_render_ticket_calendar_auth_error():
    error = CalendarError(message="Calendar auth required")
    lines = render_ticket(SAMPLE_WEATHER, error, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)
    assert "⚠ Calendar auth required" in text
    assert "--reauth" in text


def test_render_ticket_tasks_error():
    error = TaskError(message="Could not reach Vikunja")
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_EVENTS, error, "Madrid")
    text = "\n".join(lines)
    assert "⚠" in text
    assert "Could not reach Vikunja" in text
```

- [ ] **Step 6: Run all printer tests**

```bash
python -m pytest tests/test_printer.py -v
```

Expected: All 8 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add printer.py tests/test_printer.py
git commit -m "feat: printer module with ticket layout and text rendering"
```

---

## Chunk 5: Main Script + Integration

### Task 7: Main entry point

**Files:**
- Create: `daily_ticket.py`

- [ ] **Step 1: Implement daily_ticket.py**

```python
#!/usr/bin/env python3
"""Daily Ticket — morning summary printer.

Fetches weather, calendar events, and pending tasks,
then prints a summary to a POS-58 thermal receipt printer.
"""

import argparse
import configparser
import os
import sys

from dotenv import load_dotenv

from weather import fetch_weather
from calendar_events import fetch_events
from tasks import fetch_tasks
from printer import print_ticket, print_to_stdout


def load_config():
    """Load config.ini and .env files."""
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.ini")

    if not os.path.exists(config_path):
        print(f"Error: config.ini not found at {config_path}")
        print("Copy config.ini.example to config.ini and fill in your values.")
        sys.exit(1)

    config.read(config_path)

    # Load .env for calendar secrets
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    load_dotenv(env_path)

    return config


def main():
    parser = argparse.ArgumentParser(description="Print daily morning summary")
    parser.add_argument("--reauth", action="store_true", help="Re-authenticate Google Calendar OAuth")
    parser.add_argument("--no-print", action="store_true", help="Output to terminal instead of printer")
    args = parser.parse_args()

    config = load_config()

    # Fetch weather
    weather = fetch_weather(
        lat=config.getfloat("weather", "latitude"),
        lon=config.getfloat("weather", "longitude"),
        timezone=config.get("weather", "timezone", fallback="Europe/Madrid"),
    )

    # Fetch calendar events
    env_config = {
        "WORK_CLIENT_ID": os.getenv("WORK_CLIENT_ID", ""),
        "WORK_CLIENT_SECRET": os.getenv("WORK_CLIENT_SECRET", ""),
        "WORK_CALENDAR_IDS": os.getenv("WORK_CALENDAR_IDS", "primary"),
        "ENABLE_PERSONAL_CALENDAR": os.getenv("ENABLE_PERSONAL_CALENDAR", "false"),
        "PERSONAL_CLIENT_ID": os.getenv("PERSONAL_CLIENT_ID", ""),
        "PERSONAL_CLIENT_SECRET": os.getenv("PERSONAL_CLIENT_SECRET", ""),
        "PERSONAL_CALENDAR_IDS": os.getenv("PERSONAL_CALENDAR_IDS", "primary"),
    }
    events = fetch_events(env_config, reauth=args.reauth)

    # Fetch tasks
    tasks = fetch_tasks(
        base_url=config.get("vikunja", "url"),
        api_token=config.get("vikunja", "api_token"),
        project_name=config.get("vikunja", "project_name"),
    )

    city_name = config.get("weather", "city_name", fallback="Madrid")

    if args.no_print:
        print_to_stdout(weather, events, tasks, city_name)
    else:
        vendor_id = int(config.get("printer", "vendor_id"), 16)
        product_id = int(config.get("printer", "product_id"), 16)
        print_ticket(weather, events, tasks, city_name, vendor_id, product_id)
        print("Ticket printed successfully.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Test with --no-print flag (manual smoke test)**

Create a temporary `config.ini` with weather section only (calendar and tasks will error gracefully):

```bash
cd /Users/mattog/dev/matto/daily-ticket
cp config.ini.example config.ini
# Edit config.ini to set real weather coordinates (already correct for Madrid)
source venv/bin/activate
python daily_ticket.py --no-print
```

Expected: Ticket renders to stdout. Weather section shows real Madrid data. Calendar and tasks sections show error messages (expected — no real credentials yet). All three sections render without crashing.

- [ ] **Step 3: Commit**

```bash
git add daily_ticket.py
git commit -m "feat: main entry point with --no-print and --reauth flags"
```

---

### Task 8: End-to-end test with mocked data

**Files:**
- Create: `tests/test_daily_ticket.py`

- [ ] **Step 1: Write integration test**

```python
# tests/test_daily_ticket.py
"""End-to-end test: all sections render together without errors."""

from printer import render_ticket
from weather import WeatherData, WeatherError
from tasks import TaskData, TaskError
from calendar_events import CalendarData, CalendarError


def _make_weather():
    return WeatherData(
        current_temp=18.5, current_humidity=45, current_wind=12,
        current_feels_like=20, current_emoji="☀", current_condition="Sunny",
        today_min=14, today_max=22, today_rain_pct=0,
        forecast=[
            {"day": "Tue", "min": 13, "max": 20, "emoji": "🌤", "rain_pct": 10},
            {"day": "Wed", "min": 11, "max": 17, "emoji": "🌧", "rain_pct": 80},
            {"day": "Thu", "min": 12, "max": 19, "emoji": "⛅", "rain_pct": 30},
            {"day": "Fri", "min": 15, "max": 23, "emoji": "☀", "rain_pct": 5},
            {"day": "Sat", "min": 16, "max": 24, "emoji": "☀", "rain_pct": 0},
            {"day": "Sun", "min": 14, "max": 21, "emoji": "🌤", "rain_pct": 15},
        ],
    )


def _make_events():
    return CalendarData(
        work=[
            {"summary": "Standup", "start_time": "2026-03-16T09:00:00+01:00", "all_day": False, "_sort_key": "2026-03-16T09:00:00+01:00"},
        ],
        personal=[
            {"summary": "Offsite", "start_time": None, "all_day": True, "_sort_key": ""},
        ],
    )


def _make_tasks():
    return TaskData(tasks=[
        {"title": "Fix bug", "priority": 5, "description": "Critical"},
        {"title": "Groceries", "priority": 0, "description": ""},
    ])


def test_full_ticket_all_success():
    lines = render_ticket(_make_weather(), _make_events(), _make_tasks(), "Madrid")
    text = "\n".join(lines)

    assert "GOOD MORNING, MATTO" in text
    assert "WEATHER MADRID" in text
    assert "TODAY'S EVENTS" in text
    assert "PENDING TASKS" in text
    assert "2 tasks pending" in text


def test_full_ticket_all_errors():
    lines = render_ticket(
        WeatherError(message="Could not fetch weather"),
        CalendarError(message="Calendar auth required"),
        TaskError(message="Could not reach Vikunja"),
        "Madrid",
    )
    text = "\n".join(lines)

    # All three sections render with errors, nothing crashes
    assert "GOOD MORNING, MATTO" in text
    assert "⚠" in text
    assert text.count("⚠") == 3


def test_full_ticket_mixed_success_and_errors():
    lines = render_ticket(
        _make_weather(),
        CalendarError(message="Calendar auth required"),
        _make_tasks(),
        "Madrid",
    )
    text = "\n".join(lines)

    assert "14°/22°C" in text  # weather works
    assert "⚠ Calendar auth required" in text  # calendar errors
    assert "Fix bug" in text  # tasks work
```

- [ ] **Step 2: Run all tests**

```bash
python -m pytest tests/ -v
```

Expected: All tests across all modules PASS.

- [ ] **Step 3: Commit**

```bash
git add tests/test_daily_ticket.py
git commit -m "feat: end-to-end integration tests"
```

---

### Task 9: Final smoke test and cleanup

- [ ] **Step 1: Run full test suite**

```bash
cd /Users/mattog/dev/matto/daily-ticket
source venv/bin/activate
python -m pytest tests/ -v
```

Expected: All tests pass.

- [ ] **Step 2: Test --no-print with real weather data**

```bash
python daily_ticket.py --no-print
```

Expected: Weather section shows real Madrid data from Open-Meteo. Calendar and tasks sections show error messages (no credentials configured). Output is a clean 32-char-wide ticket layout.

- [ ] **Step 3: Commit any final adjustments**

Stage only changed source/test files (not config.ini or .env):

```bash
git status
# Stage specific files that changed
git commit -m "chore: final cleanup and verification"
```
