# tests/test_daily_ticket.py
"""End-to-end test: all sections render together without errors."""

from printer import render_ticket
from weather import WeatherData, WeatherError
from tasks import TaskData, TaskError
from calendar_events import CalendarData, CalendarError
from car_battery import CarBatteryData, CarBatteryError, CarStatus
from reservoir import ReservoirData, ReservoirError


def _make_weather():
    return WeatherData(
        current_temp=18.5, current_humidity=45, current_wind=12,
        current_feels_like=20, current_emoji="*", current_condition="Sunny",
        today_min=14, today_max=22, today_rain_pct=0,
        forecast=[
            {"day": "Tue", "min": 13, "max": 20, "emoji": "**", "rain_pct": 10},
            {"day": "Wed", "min": 11, "max": 17, "emoji": "//", "rain_pct": 80},
            {"day": "Thu", "min": 12, "max": 19, "emoji": "**", "rain_pct": 30},
            {"day": "Fri", "min": 15, "max": 23, "emoji": "*", "rain_pct": 5},
            {"day": "Sat", "min": 16, "max": 24, "emoji": "*", "rain_pct": 0},
            {"day": "Sun", "min": 14, "max": 21, "emoji": "**", "rain_pct": 15},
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


def _make_reservoir():
    return ReservoirData(level="62.5", updated="2026-03-15")


def _make_car_battery():
    return CarBatteryData(cars=[
        CarStatus(name="Tesla", battery_pct=76, range_km=345),
        CarStatus(name="Volvo", battery_pct=45, range_km=125),
    ])


def _make_tasks():
    return TaskData(tasks=[
        {"title": "Fix bug", "priority": 5, "description": "Critical"},
        {"title": "Groceries", "priority": 0, "description": ""},
    ])


def test_full_ticket_all_success():
    lines = render_ticket(_make_weather(), _make_reservoir(), _make_car_battery(), _make_events(), _make_tasks(), "Madrid")
    text = "\n".join(lines)

    assert "GOOD MORNING, MATTO" in text
    assert "WEATHER IN MADRID" in text
    assert "TODAY'S EVENTS" in text
    assert "PENDING TASKS" in text


def test_full_ticket_all_errors():
    lines = render_ticket(
        WeatherError(message="Could not fetch weather"),
        ReservoirError(message="Could not reach HA"),
        CarBatteryError(message="Could not reach HA"),
        CalendarError(message="Calendar auth required"),
        TaskError(message="Could not reach Vikunja"),
        "Madrid",
    )
    text = "\n".join(lines)

    assert "GOOD MORNING, MATTO" in text
    assert "/!\\" in text
    assert text.count("/!\\") == 5


def test_full_ticket_mixed_success_and_errors():
    lines = render_ticket(
        _make_weather(),
        _make_reservoir(),
        _make_car_battery(),
        CalendarError(message="Calendar auth required"),
        _make_tasks(),
        "Madrid",
    )
    text = "\n".join(lines)

    assert "14C/22C" in text  # weather works
    assert "Calendar auth required" in text  # calendar errors
    assert "Fix bug" in text  # tasks work
