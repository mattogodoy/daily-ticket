"""Fetch car battery levels from Home Assistant."""

from dataclasses import dataclass, field
from typing import List, Optional

import requests


@dataclass
class CarStatus:
    name: str
    battery_pct: Optional[int]
    range_km: Optional[int]


@dataclass
class CarBatteryData:
    cars: List[CarStatus] = field(default_factory=list)


@dataclass
class CarBatteryError:
    message: str


def _get_sensor(base_url: str, token: str, sensor_id: str) -> str:
    """Fetch a single sensor state from Home Assistant."""
    url = f"{base_url}/api/states/{sensor_id}"
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()
    return resp.json()["state"]


def fetch_car_battery(base_url: str, token: str, cars: List[dict]) -> CarBatteryData | CarBatteryError:
    """Fetch battery status for all configured cars.

    Each car dict has keys: name, battery_sensor, range_sensor.
    """
    try:
        statuses = []
        for car in cars:
            battery = _get_sensor(base_url, token, car["battery_sensor"])
            range_val = _get_sensor(base_url, token, car["range_sensor"])
            if battery in ("unknown", "unavailable") or range_val in ("unknown", "unavailable"):
                statuses.append(CarStatus(
                    name=car["name"],
                    battery_pct=None,
                    range_km=None,
                ))
            else:
                statuses.append(CarStatus(
                    name=car["name"],
                    battery_pct=int(round(float(battery))),
                    range_km=int(round(float(range_val))),
                ))
        return CarBatteryData(cars=statuses)
    except Exception as e:
        return CarBatteryError(message=str(e))
