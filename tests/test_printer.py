from weather import WeatherData
from tasks import TaskData
from calendar_events import CalendarData
from car_battery import CarBatteryData, CarBatteryError, CarStatus
from reservoir import ReservoirData, ReservoirError
from printer import render_ticket

SAMPLE_WEATHER = WeatherData(
    current_temp=18.5,
    current_humidity=45,
    current_wind=12,
    current_feels_like=20,
    current_emoji="*",
    current_condition="Sunny",
    today_min=14,
    today_max=22,
    today_rain_pct=0,
    forecast=[
        {"day": "Tue", "min": 13, "max": 20, "emoji": "**", "rain_pct": 10},
        {"day": "Wed", "min": 11, "max": 17, "emoji": "//", "rain_pct": 80},
        {"day": "Thu", "min": 12, "max": 19, "emoji": "**", "rain_pct": 30},
        {"day": "Fri", "min": 15, "max": 23, "emoji": "*", "rain_pct": 5},
        {"day": "Sat", "min": 16, "max": 24, "emoji": "*", "rain_pct": 0},
        {"day": "Sun", "min": 14, "max": 21, "emoji": "**", "rain_pct": 15},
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

SAMPLE_RESERVOIR = ReservoirData(level="62.5", updated="2026-03-15")

SAMPLE_CAR_BATTERY = CarBatteryData(cars=[
    CarStatus(name="Tesla", battery_pct=76, range_km=345),
    CarStatus(name="Volvo", battery_pct=45, range_km=125),
])


def test_render_ticket_contains_all_sections():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "GOOD MORNING, MATTO" in text
    assert "WEATHER IN MADRID" in text
    assert "TODAY'S EVENTS" in text
    assert "PENDING TASKS" in text


def test_render_ticket_weather_section():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "14C/22C" in text  # min/max
    assert "Rain: 0%" in text
    assert "Feels like:" in text


def test_render_ticket_events_grouped():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "-- Work" in text
    assert "-- Personal" in text
    assert "09:00" in text
    assert "All day" in text
    assert "Company offsite" in text


def test_render_ticket_tasks_no_numbers():
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "[ ] !!! Fix deploy pipeline" in text
    assert "[ ] !  Review PR #342" in text
    assert "[ ] Buy groceries" in text
    assert "[ ] 1." not in text


def test_render_ticket_no_events():
    empty_events = CalendarData(work=[], personal=[])
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, empty_events, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "No events today" in text


def test_render_ticket_strips_emoji_from_events():
    events = CalendarData(
        work=[{"summary": "🎉 Team party 🥳", "start_time": "2026-03-16T15:00:00+01:00", "all_day": False, "_sort_key": "2026-03-16T15:00:00+01:00"}],
        personal=[],
    )
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, events, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)

    assert "Team party" in text
    assert "🎉" not in text
    assert "🥳" not in text


from weather import WeatherError
from tasks import TaskError
from calendar_events import CalendarError


def test_render_ticket_weather_error():
    error = WeatherError(message="Could not fetch weather")
    lines = render_ticket(error, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, SAMPLE_EVENTS, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)
    assert "/!\\" in text
    assert "Could not fetch weather" in text
    assert "TODAY'S EVENTS" in text


def test_render_ticket_calendar_auth_error():
    error = CalendarError(message="Calendar auth required")
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, error, SAMPLE_TASKS, "Madrid")
    text = "\n".join(lines)
    assert "Calendar auth required" in text
    assert "--reauth" in text


def test_render_ticket_tasks_error():
    error = TaskError(message="Could not reach Vikunja")
    lines = render_ticket(SAMPLE_WEATHER, SAMPLE_RESERVOIR, SAMPLE_CAR_BATTERY, SAMPLE_EVENTS, error, "Madrid")
    text = "\n".join(lines)
    assert "/!\\" in text
    assert "Could not reach Vikunja" in text
