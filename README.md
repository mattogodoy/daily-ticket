# Daily Ticket

A Python app that prints a personalized daily morning summary to a POS-58 thermal receipt printer. Designed to run as a cron job on a Raspberry Pi.

## What it prints

- Greeting header with today's date
- Current weather and 6-day forecast (Open-Meteo API)
- Today's calendar events, work and personal (Google Calendar API)
- Water reservoir level (Home Assistant)
- Electric car battery status (Home Assistant)
- Pending tasks with priorities (Vikunja API)

Each section is independent -- if one data source fails, the rest still prints with an inline error message.

## Project structure

```
daily_ticket.py        # Main entry point / orchestrator
printer.py             # Ticket layout and printer output
weather.py             # Open-Meteo weather client
weather_bitmap.py      # Weather icons as bitmap images
calendar_events.py     # Google Calendar OAuth client
tasks.py               # Vikunja task client
reservoir.py           # Home Assistant reservoir sensor
car_battery.py         # Home Assistant vehicle sensors
config.ini.example     # Configuration template
tests/                 # Full test suite (pytest)
```

## Setup

### 1. Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp config.ini.example config.ini
```

Edit `config.ini` with your values:

- **Printer** -- USB vendor/product IDs for your POS-58
- **Weather** -- latitude, longitude, timezone
- **Vikunja** -- API URL and token
- **Home Assistant** -- URL and long-lived access token
- **Calendar** -- Google OAuth client ID/secret (create credentials in Google Cloud Console)

### 3. Authenticate Google Calendar

```bash
python daily_ticket.py --reauth
```

This opens a browser for OAuth. Tokens are saved as pickle files for future runs.

### 4. Test without a printer

```bash
python daily_ticket.py --no-print
```

### 5. Run on a schedule

```bash
# crontab example -- print every morning at 7:00
0 7 * * * cd /home/pi/daily-ticket && ./venv/bin/python daily_ticket.py
```

## Running tests

```bash
pytest tests/
```

All tests use mocks -- no external APIs or printer needed.
