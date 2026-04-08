"""Open-Meteo weather client for daily ticket."""

import time
import requests
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from datetime import datetime


# WMO Weather interpretation codes (WW)
# https://open-meteo.com/en/docs
WMO_CODES = {
    0: ("*", "Clear"),
    1: ("*", "Sunny"),
    2: ("**", "Pt.Cloud"),
    3: ("**", "Cloudy"),
    45: ("==", "Fog"),
    48: ("==", "Fog"),
    51: ("//", "Drizzle"),
    53: ("//", "Drizzle"),
    55: ("//", "Drizzle"),
    56: ("//", "Fz.Driz"),
    57: ("//", "Fz.Driz"),
    61: ("//", "Rain"),
    63: ("//", "Rain"),
    65: ("//", "Hvy Rain"),
    66: ("//", "Fz.Rain"),
    67: ("//", "Fz.Rain"),
    71: ("~~", "Snow"),
    73: ("~~", "Snow"),
    75: ("~~", "Hvy Snow"),
    77: ("~~", "Snow Grn"),
    80: ("//", "Showers"),
    81: ("//", "Showers"),
    82: ("//", "Hvy Shwr"),
    85: ("~~", "Snw Shwr"),
    86: ("~~", "Snw Shwr"),
    95: ("/!", "T-Storm"),
    96: ("/!", "T-Storm"),
    99: ("/!", "T-Storm"),
}


def wmo_to_weather(code: int) -> Tuple[str, str]:
    """Convert WMO weather code to (emoji, short_text)."""
    return WMO_CODES.get(code, ("?", "Unknown"))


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
    last_error = None
    for attempt in range(3):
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

        except requests.exceptions.HTTPError as e:
            last_error = e
            if e.response is not None and e.response.status_code in (502, 503, 504) and attempt < 2:
                time.sleep(2)
                continue
            return WeatherError(message=f"Could not fetch weather: {e}")

        except Exception as e:
            return WeatherError(message=f"Could not fetch weather: {e}")

    return WeatherError(message=f"Could not fetch weather: {last_error}")
