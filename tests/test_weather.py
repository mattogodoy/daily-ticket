import requests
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
