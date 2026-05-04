"""Weather client for daily ticket. Open-Meteo primary, met.no fallback."""

import time
import requests
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# met.no Terms of Service require an identifying User-Agent with contact info.
METNO_USER_AGENT = "daily-ticket/1.0 mattog@spotify.com"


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
    """Fetch 7-day weather. Tries Open-Meteo first, falls back to met.no."""
    open_meteo_error: Optional[Exception] = None
    for attempt in range(3):
        try:
            return _fetch_open_meteo(lat, lon, timezone)
        except requests.exceptions.HTTPError as e:
            open_meteo_error = e
            if e.response is not None and e.response.status_code in (502, 503, 504) and attempt < 2:
                time.sleep(2)
                continue
            break
        except Exception as e:
            open_meteo_error = e
            break

    try:
        return _fetch_metno(lat, lon, timezone)
    except Exception as metno_error:
        return WeatherError(
            message=f"Could not fetch weather: open-meteo: {open_meteo_error}; met.no: {metno_error}"
        )


def _fetch_open_meteo(lat: float, lon: float, timezone: str) -> WeatherData:
    """Fetch from Open-Meteo. Raises on failure."""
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

    current_emoji, current_condition = wmo_to_weather(current["weather_code"])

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


# met.no symbol_code (with _day/_night/_polartwilight suffix stripped)
# mapped to (emoji, condition) using the same pseudographic style as WMO_CODES.
METNO_SYMBOLS = {
    "clearsky": ("*", "Clear"),
    "fair": ("*", "Sunny"),
    "partlycloudy": ("**", "Pt.Cloud"),
    "cloudy": ("**", "Cloudy"),
    "fog": ("==", "Fog"),
    "lightrain": ("//", "Drizzle"),
    "lightrainshowers": ("//", "Drizzle"),
    "rain": ("//", "Rain"),
    "rainshowers": ("//", "Showers"),
    "heavyrain": ("//", "Hvy Rain"),
    "heavyrainshowers": ("//", "Hvy Shwr"),
    "lightsleet": ("//", "Fz.Driz"),
    "lightsleetshowers": ("//", "Fz.Driz"),
    "sleet": ("//", "Fz.Rain"),
    "sleetshowers": ("//", "Fz.Rain"),
    "heavysleet": ("//", "Fz.Rain"),
    "heavysleetshowers": ("//", "Fz.Rain"),
    "lightsnow": ("~~", "Snow"),
    "lightsnowshowers": ("~~", "Snw Shwr"),
    "snow": ("~~", "Snow"),
    "snowshowers": ("~~", "Snw Shwr"),
    "heavysnow": ("~~", "Hvy Snow"),
    "heavysnowshowers": ("~~", "Snw Shwr"),
}


def _metno_symbol_to_weather(symbol: str) -> Tuple[str, str]:
    base = symbol.replace("_polartwilight", "").replace("_day", "").replace("_night", "")
    if "thunder" in base:
        return ("/!", "T-Storm")
    return METNO_SYMBOLS.get(base, ("?", "Unknown"))


def _precip_amount_to_pct(mm: float) -> int:
    """Heuristic: convert mm of forecast precipitation to a probability-ish percentage.
    met.no's `complete` endpoint only includes probability_of_precipitation in some
    regions (mainly Nordics), so for general use we estimate from amount."""
    if mm <= 0:
        return 0
    if mm < 0.5:
        return 20
    if mm < 2:
        return 50
    if mm < 5:
        return 75
    return 90


def _fetch_metno(lat: float, lon: float, timezone: str) -> WeatherData:
    """Fetch from met.no Locationforecast 2.0 (complete). Raises on failure."""
    response = requests.get(
        "https://api.met.no/weatherapi/locationforecast/2.0/complete",
        params={"lat": lat, "lon": lon},
        headers={"User-Agent": METNO_USER_AGENT},
        timeout=10,
    )
    response.raise_for_status()
    timeseries = response.json()["properties"]["timeseries"]
    if not timeseries:
        raise ValueError("met.no returned empty timeseries")

    tz = ZoneInfo(timezone)

    # Group entries by local date.
    by_date: dict = {}
    for entry in timeseries:
        utc_dt = datetime.fromisoformat(entry["time"].replace("Z", "+00:00"))
        local_dt = utc_dt.astimezone(tz)
        by_date.setdefault(local_dt.date(), []).append((entry, local_dt))

    # Current conditions = first timeseries entry.
    first_entry = timeseries[0]
    instant = first_entry["data"]["instant"]["details"]
    next_block = first_entry["data"].get("next_1_hours") or first_entry["data"].get("next_6_hours") or {}
    current_symbol = next_block.get("summary", {}).get("symbol_code", "")
    current_emoji, current_condition = _metno_symbol_to_weather(current_symbol)

    today = datetime.now(tz).date()
    today_min, today_max, today_rain_pct = _aggregate_metno_day(by_date.get(today, []))

    forecast = []
    for i in range(1, 7):
        d = today + timedelta(days=i)
        entries = by_date.get(d, [])
        if not entries:
            continue
        d_min, d_max, d_rain = _aggregate_metno_day(entries)
        d_emoji, _ = _metno_pick_day_symbol(entries)
        forecast.append({
            "day": d.strftime("%a"),
            "min": d_min,
            "max": d_max,
            "emoji": d_emoji,
            "rain_pct": d_rain,
        })

    return WeatherData(
        current_temp=instant["air_temperature"],
        current_humidity=round(instant["relative_humidity"]),
        current_wind=instant["wind_speed"] * 3.6,  # m/s -> km/h to match Open-Meteo
        current_feels_like=instant["air_temperature"],  # met.no has no apparent temp
        current_emoji=current_emoji,
        current_condition=current_condition,
        today_min=today_min,
        today_max=today_max,
        today_rain_pct=today_rain_pct,
        forecast=forecast,
    )


def _aggregate_metno_day(entries: list) -> Tuple[float, float, int]:
    """Compute (min_temp, max_temp, rain_pct) for one day's entries."""
    if not entries:
        return 0.0, 0.0, 0

    temps = [e[0]["data"]["instant"]["details"]["air_temperature"] for e in entries]

    # Prefer probability_of_precipitation if any window provides it; otherwise
    # fall back to a heuristic over the worst 6-hour window's precipitation amount.
    max_prob: Optional[float] = None
    max_precip = 0.0
    for entry, _ in entries:
        for block_name in ("next_6_hours", "next_1_hours"):
            details = entry["data"].get(block_name, {}).get("details", {})
            prob = details.get("probability_of_precipitation")
            if prob is not None:
                max_prob = prob if max_prob is None else max(max_prob, prob)
            precip = details.get("precipitation_amount")
            if precip is not None:
                max_precip = max(max_precip, precip)

    rain_pct = int(round(max_prob)) if max_prob is not None else _precip_amount_to_pct(max_precip)

    return round(min(temps), 1), round(max(temps), 1), rain_pct


def _metno_pick_day_symbol(entries: list) -> Tuple[str, str]:
    """Pick the symbol for a forecast day using the entry closest to local noon."""
    best_entry = min(entries, key=lambda e: abs(e[1].hour - 12))[0]
    block = best_entry["data"].get("next_6_hours") or best_entry["data"].get("next_1_hours") or {}
    return _metno_symbol_to_weather(block.get("summary", {}).get("symbol_code", ""))
