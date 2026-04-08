"""POS-58 thermal printer layout and connection for daily ticket."""

import re
import unicodedata
from datetime import datetime
from typing import List, Optional

from weather import WeatherData, WeatherError
from tasks import TaskData, TaskError
from calendar_events import CalendarData, CalendarError
from weather_bitmap import render_weather_image, render_weather_error_image
from car_battery import CarBatteryData, CarBatteryError
from reservoir import ReservoirData, ReservoirError

WIDTH = 32

def _strip_emoji(text: str) -> str:
    """Replace accented characters with ASCII equivalents and remove the rest."""
    normalized = unicodedata.normalize('NFKD', text)
    return "".join(c for c in normalized if ord(c) < 128).strip()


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
    lines.append("  +----------------------------+")
    lines.append("  |    GOOD MORNING, MATTO     |")
    lines.append("  +----------------------------+")
    now = datetime.now()
    date_str = now.strftime("%A, %d %B %Y")
    lines.append(_center(date_str))
    lines.append("")


def _render_weather(lines: List[str], weather, city_name: str):
    """Render weather section."""
    lines.append("=" * WIDTH)
    lines.append(_center(f"WEATHER IN {city_name.upper()}"))
    lines.append("=" * WIDTH)

    if isinstance(weather, WeatherError):
        lines.append(f" /!\\ {weather.message}")
        return

    lines.append(f"  TODAY: {weather.current_emoji:2s} {weather.current_condition}")
    lines.append(f"  {weather.today_min:.0f}C/{weather.today_max:.0f}C")
    lines.append(f"  Feels like: {weather.current_feels_like:.0f}C")
    lines.append(f"  Humidity: {weather.current_humidity}%  Wind: {weather.current_wind:.0f}km/h")
    lines.append(f"  Rain: {weather.today_rain_pct}%")
    lines.append("-" * WIDTH)

    for day in weather.forecast:
        rain_str = f"{day['rain_pct']}%".rjust(4)
        lines.append(f" {day['day']}  {day['emoji']:2s}  {day['min']:.0f}C/{day['max']:.0f}C  R:{rain_str}")


def _render_reservoir(lines: List[str], reservoir):
    """Render reservoir section."""
    lines.append("")
    lines.append("=" * WIDTH)
    lines.append(_center("PANTANO DE VALMAYOR"))
    lines.append("=" * WIDTH)

    if isinstance(reservoir, ReservoirError):
        lines.append(f" /!\\ {reservoir.message}")
        return

    lines.append(f"  Level: {reservoir.level}%")
    lines.append(f"  Updated on: {reservoir.updated}")


def _render_car_battery(lines: List[str], car_battery):
    """Render car battery section."""
    lines.append("")
    lines.append("=" * WIDTH)
    lines.append(_center("CAR BATTERY"))
    lines.append("=" * WIDTH)

    if isinstance(car_battery, CarBatteryError):
        lines.append(f" /!\\ {car_battery.message}")
        return

    for car in car_battery.cars:
        if car.battery_pct is None:
            lines.append(f"  {car.name}: unavailable")
        else:
            lines.append(f"  {car.name}: {car.battery_pct}% ({car.range_km} kms)")


def _render_events(lines: List[str], events):
    """Render calendar events section."""
    lines.append("")
    lines.append("=" * WIDTH)
    lines.append(_center("TODAY'S EVENTS"))
    lines.append("=" * WIDTH)

    if isinstance(events, CalendarError):
        if "auth" in events.message.lower():
            lines.append(" /!\\ Calendar auth required")
            lines.append("   Run: python3 daily_ticket.py")
            lines.append("   --reauth")
        else:
            lines.append(f" /!\\ {events.message}")
        return

    if not events.work and not events.personal:
        lines.append(_center("No events today"))
        return

    if events.work:
        lines.append("-- Work " + "-" * (WIDTH - 8))
        for event in events.work:
            summary = _strip_emoji(event["summary"])
            if event["all_day"]:
                lines.append(f" All day  {summary}")
            else:
                time_str = datetime.fromisoformat(event["start_time"]).strftime("%H:%M")
                lines.append(f" {time_str}  {summary}")

    if events.personal:
        lines.append("-- Personal " + "-" * (WIDTH - 12))
        for event in events.personal:
            summary = _strip_emoji(event["summary"])
            if event["all_day"]:
                lines.append(f" All day  {summary}")
            else:
                time_str = datetime.fromisoformat(event["start_time"]).strftime("%H:%M")
                lines.append(f" {time_str}  {summary}")


def _render_tasks(lines: List[str], tasks):
    """Render pending tasks section."""
    lines.append("")
    lines.append("=" * WIDTH)
    lines.append(_center("PENDING TASKS"))
    lines.append("=" * WIDTH)

    if isinstance(tasks, TaskError):
        lines.append(f" /!\\ {tasks.message}")
        return

    if not tasks.tasks:
        lines.append(_center("No pending tasks"))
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


def render_ticket_text(weather, reservoir, car_battery, events, tasks, city_name: str) -> List[str]:
    """Render the complete ticket as text lines (weather included as text fallback)."""
    lines = []
    _render_header(lines)
    _render_weather(lines, weather, city_name)
    _render_reservoir(lines, reservoir)
    _render_car_battery(lines, car_battery)
    _render_events(lines, events)
    _render_tasks(lines, tasks)
    return lines


# Keep backward compat for tests
render_ticket = render_ticket_text


def print_ticket(weather, reservoir, car_battery, events, tasks, city_name: str, vendor_id: int, product_id: int):
    """Print the ticket to the POS-58 thermal printer via USB."""
    from escpos.printer import Usb

    printer = Usb(vendor_id, product_id)

    # Header as text
    header_lines: List[str] = []
    _render_header(header_lines)

    for line in header_lines:
        printer.text(line + "\n")

    # Weather title as text, content as bitmap
    weather_title_lines: List[str] = []
    weather_title_lines.append("=" * WIDTH)
    weather_title_lines.append(_center(f"WEATHER IN {city_name.upper()}"))
    weather_title_lines.append("=" * WIDTH)
    for line in weather_title_lines:
        printer.text(line + "\n")

    if isinstance(weather, WeatherError):
        weather_img = render_weather_error_image(weather.message, city_name)
    else:
        weather_img = render_weather_image(weather, city_name)
    printer.image(weather_img, center=False)

    # Reservoir, car battery, events, and tasks as text
    remaining_lines: List[str] = []
    _render_reservoir(remaining_lines, reservoir)
    _render_car_battery(remaining_lines, car_battery)
    _render_events(remaining_lines, events)
    _render_tasks(remaining_lines, tasks)

    for line in remaining_lines:
        printer.text(line + "\n")

    printer.cut()


def print_to_stdout(weather, reservoir, car_battery, events, tasks, city_name: str):
    """Print the ticket to stdout (for testing without printer).

    Weather is shown as text fallback since bitmap can't display in terminal.
    """
    lines = render_ticket_text(weather, reservoir, car_battery, events, tasks, city_name)
    for line in lines:
        print(line)
