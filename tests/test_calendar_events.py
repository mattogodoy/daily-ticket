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
