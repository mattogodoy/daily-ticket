"""Tests for weather bitmap rendering."""

from PIL import Image
from weather import WeatherData, WeatherError
from weather_bitmap import render_weather_image, render_weather_error_image, IMG_WIDTH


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
            {"day": "Sun", "min": 14, "max": 21, "emoji": "~~", "rain_pct": 15},
        ],
    )


def test_render_weather_image_returns_pil_image():
    img = render_weather_image(_make_weather(), "Madrid")
    assert isinstance(img, Image.Image)


def test_render_weather_image_mode_and_width():
    img = render_weather_image(_make_weather(), "Madrid")
    assert img.mode == "1"
    assert img.width == IMG_WIDTH


def test_render_weather_image_has_content():
    """Image should have some black pixels (not entirely white)."""
    img = render_weather_image(_make_weather(), "Madrid")
    pixels = list(img.getdata())
    assert 0 in pixels


def test_render_weather_error_image_returns_pil_image():
    img = render_weather_error_image("Could not fetch weather", "Madrid")
    assert isinstance(img, Image.Image)


def test_render_weather_error_image_mode_and_width():
    img = render_weather_error_image("Could not fetch weather", "Madrid")
    assert img.mode == "1"
    assert img.width == IMG_WIDTH


def test_render_weather_error_image_has_content():
    img = render_weather_error_image("Could not fetch weather", "Madrid")
    pixels = list(img.getdata())
    assert 0 in pixels


def test_render_weather_image_all_icon_types():
    """Each emoji code should render without error."""
    for emoji in ["*", "**", "//", "~~", "==", "/!"]:
        weather = WeatherData(
            current_temp=18, current_humidity=50, current_wind=10,
            current_feels_like=18, current_emoji=emoji, current_condition="Test",
            today_min=10, today_max=20, today_rain_pct=0,
            forecast=[
                {"day": "Mon", "min": 10, "max": 20, "emoji": emoji, "rain_pct": 0},
            ] * 6,
        )
        img = render_weather_image(weather, "Madrid")
        assert img.width == IMG_WIDTH
