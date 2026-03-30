"""Render weather section as a bitmap image for POS-58 thermal printer.

Uses Pillow to draw text + weather icons as a 384px-wide monochrome image.
"""

from PIL import Image, ImageDraw, ImageFont
from weather import WeatherData, WeatherError

# POS-58 printer width in pixels
IMG_WIDTH = 384

# Try to use a monospace font, fall back to default
def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Get a font, trying common monospace paths."""
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",       # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",  # Linux bold
        "/System/Library/Fonts/Menlo.ttc",                            # macOS
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",                   # Arch
    ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default(size)


def _draw_sun(draw: ImageDraw.Draw, cx: int, cy: int, r: int = 8):
    """Draw a sun icon: circle with rays."""
    # Center circle
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill="black")
    # Rays
    ray_len = 4
    gap = 2
    for angle in range(0, 360, 45):
        import math
        rad = math.radians(angle)
        x1 = cx + int((r + gap) * math.cos(rad))
        y1 = cy + int((r + gap) * math.sin(rad))
        x2 = cx + int((r + gap + ray_len) * math.cos(rad))
        y2 = cy + int((r + gap + ray_len) * math.sin(rad))
        draw.line([x1, y1, x2, y2], fill="black", width=2)


def _draw_cloud(draw: ImageDraw.Draw, cx: int, cy: int):
    """Draw a cloud icon."""
    draw.ellipse([cx - 12, cy - 6, cx, cy + 6], fill="black")
    draw.ellipse([cx - 6, cy - 10, cx + 8, cy + 2], fill="black")
    draw.ellipse([cx - 2, cy - 6, cx + 12, cy + 6], fill="black")
    # Flat bottom
    draw.rectangle([cx - 10, cy + 2, cx + 10, cy + 6], fill="black")


def _draw_rain(draw: ImageDraw.Draw, cx: int, cy: int):
    """Draw rain icon: cloud + drops."""
    _draw_cloud(draw, cx, cy - 4)
    # Rain drops
    for dx in [-6, 0, 6]:
        draw.line([cx + dx, cy + 6, cx + dx - 2, cy + 12], fill="black", width=2)


def _draw_snow(draw: ImageDraw.Draw, cx: int, cy: int):
    """Draw snow icon: cloud + dots."""
    _draw_cloud(draw, cx, cy - 4)
    # Snow dots
    for dx in [-6, 0, 6]:
        draw.ellipse([cx + dx - 1, cy + 7, cx + dx + 1, cy + 9], fill="black")
        draw.ellipse([cx + dx - 4, cy + 11, cx + dx - 2, cy + 13], fill="black")


def _draw_fog(draw: ImageDraw.Draw, cx: int, cy: int):
    """Draw fog icon: horizontal lines."""
    for dy in [-6, -2, 2, 6]:
        draw.line([cx - 12, cy + dy, cx + 12, cy + dy], fill="black", width=2)


def _draw_storm(draw: ImageDraw.Draw, cx: int, cy: int):
    """Draw storm icon: cloud + lightning bolt."""
    _draw_cloud(draw, cx, cy - 4)
    # Lightning bolt
    bolt = [(cx, cy + 4), (cx - 3, cy + 9), (cx + 1, cy + 9), (cx - 2, cy + 14)]
    draw.line(bolt, fill="black", width=2)


def _draw_partly_cloudy(draw: ImageDraw.Draw, cx: int, cy: int):
    """Draw partly cloudy: small sun + cloud."""
    _draw_sun(draw, cx - 4, cy - 4, r=5)
    _draw_cloud(draw, cx + 2, cy + 2)


def _draw_umbrella(draw: ImageDraw.Draw, cx: int, cy: int):
    """Draw a small umbrella icon."""
    # Canopy (half circle)
    draw.arc([cx - 8, cy - 8, cx + 8, cy + 4], start=180, end=0, fill="black", width=2)
    # Handle (vertical line)
    draw.line([cx, cy - 2, cx, cy + 6], fill="black", width=2)
    # Hook at bottom
    draw.arc([cx - 3, cy + 3, cx + 1, cy + 7], start=0, end=180, fill="black", width=2)


# Map ASCII weather codes to drawing functions
_ICON_DRAW = {
    "*": _draw_sun,
    "**": _draw_partly_cloudy,
    "//": _draw_rain,
    "~~": _draw_snow,
    "==": _draw_fog,
    "/!": _draw_storm,
}


def render_weather_image(weather: WeatherData, city_name: str) -> Image.Image:
    """Render the weather section as a monochrome bitmap image.

    Returns a PIL Image (mode "1") sized 384px wide.
    """
    font = _get_font(24)
    font_sm = _get_font(20)

    line_h = 30
    row_h = 36
    padding = 8

    # Calculate height: today block + separator + 6 forecast rows
    today_lines = 5  # condition, temp, feels like, humidity, rain
    forecast_rows = 6
    height = (
        padding
        + today_lines * line_h
        + 4               # separator
        + forecast_rows * row_h
        + padding
    )

    img = Image.new("1", (IMG_WIDTH, height), "white")
    draw = ImageDraw.Draw(img)
    y = padding

    # Today: icon + condition
    icon_code = weather.current_emoji
    icon_fn = _ICON_DRAW.get(icon_code, _draw_sun)
    icon_fn(draw, 30, y + 18)
    draw.text((55, y), f"{weather.current_condition}", fill="black", font=font)
    y += line_h

    # Today: temperature
    draw.text((55, y), f"{weather.today_min:.0f}\u00b0/{weather.today_max:.0f}\u00b0C", fill="black", font=font)
    y += line_h

    # Feels like
    draw.text((16, y), f"Feels like: {weather.current_feels_like:.0f}\u00b0C", fill="black", font=font_sm)
    y += line_h

    # Humidity + wind
    draw.text((16, y), f"Humidity: {weather.current_humidity}%  Wind: {weather.current_wind:.0f}km/h", fill="black", font=font_sm)
    y += line_h

    # Rain probability
    draw.text((16, y), f"Rain: {weather.today_rain_pct}%", fill="black", font=font_sm)
    y += line_h

    # Separator
    draw.line([10, y, IMG_WIDTH - 10, y], fill="black", width=1)
    y += 6

    # Forecast rows
    col_day = 16
    col_icon = 90
    col_temp = 140
    col_rain = 300

    for day in weather.forecast:
        icon_cy = y + row_h // 2

        # Day name
        draw.text((col_day, y + 8), day["day"], fill="black", font=font)

        # Weather icon
        icon_fn = _ICON_DRAW.get(day["emoji"], _draw_sun)
        icon_fn(draw, col_icon + 14, icon_cy)

        # Temperature
        draw.text((col_temp, y + 8), f"{day['min']:.0f}\u00b0/{day['max']:.0f}\u00b0C", fill="black", font=font)

        # Rain — umbrella icon + percentage
        _draw_umbrella(draw, col_rain, icon_cy)
        draw.text((col_rain + 16, y + 8), f"{day['rain_pct']}%", fill="black", font=font_sm)

        y += row_h

    return img


def render_weather_error_image(message: str, city_name: str) -> Image.Image:
    """Render a weather error as a bitmap."""
    font = _get_font(24)

    height = 40
    img = Image.new("1", (IMG_WIDTH, height), "white")
    draw = ImageDraw.Draw(img)

    draw.text((16, 8), f"/!\\ {message}", fill="black", font=font)

    return img
