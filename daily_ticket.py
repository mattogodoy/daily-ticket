#!/usr/bin/env python3
"""Daily Ticket — morning summary printer.

Fetches weather, calendar events, and pending tasks,
then prints a summary to a POS-58 thermal receipt printer.
"""

import argparse
import configparser
import os
import sys

from weather import fetch_weather
from car_battery import fetch_car_battery
from reservoir import fetch_reservoir
from calendar_events import fetch_events
from tasks import fetch_tasks
from printer import print_ticket, print_to_stdout


def load_config():
    """Load config.ini."""
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.ini")

    if not os.path.exists(config_path):
        print(f"Error: config.ini not found at {config_path}")
        print("Copy config.ini.example to config.ini and fill in your values.")
        sys.exit(1)

    config.read(config_path)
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
    cal_config = {
        "WORK_CLIENT_ID": config.get("calendar", "work_client_id", fallback=""),
        "WORK_CLIENT_SECRET": config.get("calendar", "work_client_secret", fallback=""),
        "WORK_CALENDAR_IDS": config.get("calendar", "work_calendar_ids", fallback="primary"),
        "ENABLE_PERSONAL_CALENDAR": config.get("calendar", "enable_personal", fallback="false"),
        "PERSONAL_CLIENT_ID": config.get("calendar", "personal_client_id", fallback=""),
        "PERSONAL_CLIENT_SECRET": config.get("calendar", "personal_client_secret", fallback=""),
        "PERSONAL_CALENDAR_IDS": config.get("calendar", "personal_calendar_ids", fallback="primary"),
    }
    events = fetch_events(cal_config, reauth=args.reauth)

    # Fetch Home Assistant data (reservoir + car battery)
    from reservoir import ReservoirError
    from car_battery import CarBatteryError

    ha_url = config.get("homeassistant", "url", fallback="")
    ha_token = config.get("homeassistant", "token", fallback="")

    if ha_url and ha_token:
        reservoir = fetch_reservoir(
            base_url=ha_url,
            token=ha_token,
            level_sensor=config.get("reservoir", "level_sensor", fallback="sensor.nivel_valmayor"),
            date_sensor=config.get("reservoir", "date_sensor", fallback="sensor.fecha_actualizacion_valmayor"),
        )

        ha_cars = []
        for section in config.sections():
            if section.startswith("car:"):
                ha_cars.append({
                    "name": config.get(section, "name"),
                    "battery_sensor": config.get(section, "battery_sensor"),
                    "range_sensor": config.get(section, "range_sensor"),
                })
        car_battery = fetch_car_battery(
            base_url=ha_url,
            token=ha_token,
            cars=ha_cars,
        )
    else:
        reservoir = ReservoirError(message="Home Assistant not configured")
        car_battery = CarBatteryError(message="Home Assistant not configured")

    # Fetch tasks
    tasks = fetch_tasks(
        base_url=config.get("vikunja", "url"),
        api_token=config.get("vikunja", "api_token"),
        project_name=config.get("vikunja", "project_name"),
    )

    city_name = config.get("weather", "city_name", fallback="Madrid")

    if args.no_print:
        print_to_stdout(weather, reservoir, car_battery, events, tasks, city_name)
    else:
        vendor_id = int(config.get("printer", "vendor_id"), 16)
        product_id = int(config.get("printer", "product_id"), 16)
        print_ticket(weather, reservoir, car_battery, events, tasks, city_name, vendor_id, product_id)
        print("Ticket printed successfully.")


if __name__ == "__main__":
    main()
