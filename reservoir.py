"""Fetch reservoir level from Home Assistant."""

from dataclasses import dataclass

import requests


@dataclass
class ReservoirData:
    level: str
    updated: str


@dataclass
class ReservoirError:
    message: str


def _get_sensor(base_url: str, token: str, sensor_id: str) -> str:
    """Fetch a single sensor state from Home Assistant."""
    url = f"{base_url}/api/states/{sensor_id}"
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()
    return resp.json()["state"]


def fetch_reservoir(base_url: str, token: str, level_sensor: str, date_sensor: str) -> ReservoirData | ReservoirError:
    """Fetch reservoir level and last update date."""
    try:
        level = _get_sensor(base_url, token, level_sensor)
        updated = _get_sensor(base_url, token, date_sensor)
        return ReservoirData(level=level, updated=updated)
    except Exception as e:
        return ReservoirError(message=str(e))
