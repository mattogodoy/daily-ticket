# Daily Ticket — Design Spec

A Python app that prints a daily morning summary to a POS-58 thermal receipt printer. Runs as a cron job on a Raspberry Pi.

## Sections (in order)

### 1. Header

```
  ╔════════════════════════════╗
  ║    GOOD MORNING, MATTO     ║
  ╚════════════════════════════╝
    Monday, 16 March 2026
```

- Greeting in a box, centered
- Date with weekday and month as text, centered below

### 2. Weather (Madrid, Spain)

```
================================
      WEATHER MADRID
================================
  TODAY: ☀ Sunny  14°/22°C
  Feels like: 24°C
  Humidity: 45%  Wind: 12km/h
  Rain: 0%
--------------------------------
 Tue  🌤  13°/20°  ☂ 10%
 Wed  🌧  11°/17°  ☂ 80%
 Thu  ⛅  12°/19°  ☂ 30%
 Fri  ☀  15°/23°  ☂ 5%
 Sat  ☀  16°/24°  ☂ 0%
 Sun  🌤  14°/21°  ☂ 15%
================================
```

- **Data source:** Open-Meteo free API (no API key required)
- **Location:** Madrid, Spain (lat: 40.42, lon: -3.70)
- **Today:** Emoji + condition text, min°/max°C, feels-like, humidity, wind speed, rain probability
- **Remaining 6 days:** One row per day — day name, emoji, min°/max°, ☂ rain probability %
- **Temperature format:** Always min/max (low first, high second)
- **Weather emoji mapping:** WMO weather codes mapped to emoji (☀ sunny, 🌤 partly cloudy, ⛅ cloudy, 🌧 rain, 🌨 snow, ⛈ thunderstorm, 🌫 fog)

### 3. Calendar Events

```
================================
       TODAY'S EVENTS
================================
-- Work -----------------------
 09:00  Team standup
 10:30  1:1 with manager
-- Personal -------------------
 12:30  Dentist
 19:00  Dinner with Ana
================================
```

- **Data source:** Google Calendar API (adapted from `cal-get` project)
- **Grouped by calendar type:** Work events first, then personal
- **Format:** `HH:MM  Event title` per line, left-aligned
- **Separator:** `-- Work ----` / `-- Personal ----` padded with dashes to 32 chars
- **Filtering:** Same as existing `cal-get` logic (skip "Lunch time", filter on-call for user's name, skip declined events)
- **All-day events:** Displayed at the top of their group with `All day` instead of a time (e.g., ` All day  Company offsite`)
- **Empty state:** If no events, print `No events today` centered

### 4. Pending Tasks

```
================================
       PENDING TASKS
================================
[ ] !!! Fix deploy pipeline
    Blocking release since Fri

[ ] !  Review PR #342
    Auth refactor from Carlos

[ ] Buy groceries

[ ] Call electrician
--------------------------------
       4 tasks pending
================================
```

- **Data source:** Vikunja API (adapted from `pos-58` project)
- **Format:** `[ ] [priority] Title` — no numbering
- **Priority indicators:** `!!!` for priority >= 4, `!` for priority 1-3, none for 0
- **Descriptions:** Wrapped to 28 chars (32 minus 4-space indent), max 2 lines, indented 4 spaces
- **Sorting:** Priority descending, then creation date
- **Footer line:** `N tasks pending` centered

### 5. No Footer

Ticket ends cleanly after the tasks section with the final `================================` line, followed by a paper cut command.

## Error Handling

Each section is independent. If a data source fails, print an inline error and continue with the remaining sections. The ticket always prints.

**Calendar auth failure:**
```
================================
       TODAY'S EVENTS
================================
 ⚠ Calendar auth required
   Run: python3 daily_ticket.py
   --reauth
================================
```

**Vikunja unreachable:**
```
================================
       PENDING TASKS
================================
 ⚠ Could not reach Vikunja
================================
```

**Weather API failure:**
```
================================
      WEATHER MADRID
================================
 ⚠ Could not fetch weather
================================
```

## Architecture

### Approach: Single Python script

One project in `daily-ticket/` that adapts logic from the existing `cal-get` and `pos-58` projects.

### Project Structure

```
daily-ticket/
├── daily_ticket.py      # Main entry point — orchestrates all sections
├── weather.py           # Open-Meteo API client + WMO code mapping
├── calendar_events.py   # Google Calendar client (adapted from cal-get)
├── tasks.py             # Vikunja API client (adapted from pos-58)
├── printer.py           # POS-58 USB connection + ticket layout/formatting
├── config.ini           # Printer USB IDs, Vikunja URL/token, project name
├── requirements.txt     # python-escpos, google-auth, requests, python-dotenv
└── .env                 # Google Calendar OAuth client IDs/secrets
```

### Data Flow

1. `daily_ticket.py` calls each module's fetch function
2. Each module returns **structured data** (dicts/lists), not formatted strings
3. On failure, modules return an error object instead of raising
4. `printer.py` receives all three data sets and renders the complete ticket layout
5. Sends to POS-58 via `python-escpos` over USB

### Modules

**`weather.py`**
- `fetch_weather(lat, lon) -> WeatherData | WeatherError`
- Calls Open-Meteo API: `https://api.open-meteo.com/v1/forecast`
- Parameters: latitude, longitude, timezone=Europe/Madrid, daily (temperature_2m_max, temperature_2m_min, weathercode, precipitation_probability_max), current (temperature_2m, relative_humidity_2m, wind_speed_10, apparent_temperature, weather_code)
- Maps WMO weather codes to emoji and condition text
- Returns today's detail + 6-day forecast
- **Emoji caveat:** POS-58 printers may not support Unicode emoji. If emoji don't render, fall back to ASCII substitutes (e.g., `*` for sun, `~` for rain). Test on actual hardware during implementation.

**`calendar_events.py`**
- `fetch_events(config) -> CalendarData | CalendarError`
- Adapted from `cal-get/cal-get.py` — same dual-account OAuth flow
- Same filtering logic (lunch, on-call, declined)
- Returns events grouped by calendar type (work/personal), sorted chronologically within each group
- Supports `--reauth` flag to force re-authentication (deletes pickle token files and re-runs OAuth flow)

**`tasks.py`**
- `fetch_tasks(config) -> TaskData | TaskError`
- Adapted from `pos-58` — same `VikunjaClient` class
- Returns pending tasks sorted by priority then creation date

**`printer.py`**
- `print_ticket(weather, events, tasks, printer_config)`
- Connects to POS-58 via `escpos.printer.Usb(vendor_id, product_id)`
- Renders each section, substituting error messages for failed sections
- Ends with paper cut command
- Printer width: 32 characters

**`daily_ticket.py`**
- Main entry point
- Loads config from `config.ini` and `.env`
- Calls all three fetch functions
- Passes results to `printer.py`
- CLI flags: `--reauth` (delete OAuth token pickle files and re-run authentication), `--no-print` (render the 32-char ticket layout to stdout instead of the printer, for testing)

### Configuration

**`config.ini`:**
```ini
[printer]
vendor_id = 0x28e9
product_id = 0x0289

[vikunja]
url = https://vikunja.homelab.matto.io
api_token = <token>
project_name = Daily tasks

[weather]
latitude = 40.4168
longitude = -3.7038
city_name = Madrid
timezone = Europe/Madrid
```

**`.env`:** (same format as `cal-get`)
```
WORK_CLIENT_ID=...
WORK_CLIENT_SECRET=...
WORK_CALENDAR_IDS=...
ENABLE_PERSONAL_CALENDAR=true
PERSONAL_CLIENT_ID=...
PERSONAL_CLIENT_SECRET=...
PERSONAL_CALENDAR_IDS=...
```

### Deployment

- Runs on a Raspberry Pi (always-on)
- Cron entry: `0 7 * * * cd /home/pi/daily-ticket && /home/pi/daily-ticket/venv/bin/python daily_ticket.py`
- Python virtual environment with dependencies from `requirements.txt`
- Google Calendar OAuth tokens stored as pickle files in the `daily-ticket/` project directory (`token_work.pickle`, `token_personal.pickle`). Initial auth requires running `daily_ticket.py --reauth` interactively once.

### Dependencies

```
python-escpos>=3.0
google-auth>=2.28.0
google-auth-oauthlib>=1.2.0
google-auth-httplib2>=0.2.0
google-api-python-client>=2.117.0
python-dotenv>=1.0.1
requests>=2.31.0
pyusb>=1.2.1
```
