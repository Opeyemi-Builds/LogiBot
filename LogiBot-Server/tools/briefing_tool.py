"""Daily briefing: calendar + important unread email + weather in one call."""
from datetime import datetime, timedelta, timezone

from tools.calendar_tool import list_calendar_events
from tools.gmail_tool import search_emails, read_email
from tools.weather_tool import get_weather

LAGOS = timezone(timedelta(hours=1))


def get_daily_briefing(location: str = "Lagos") -> dict:
    now = datetime.now(LAGOS)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = day_start + timedelta(days=1)

    # Calendar for today
    events = list_calendar_events(
        start_iso=day_start.isoformat(),
        end_iso=day_end.isoformat(),
        max_results=15,
    )

    # Important unread emails: unread from last 24h, top 5.
    emails = search_emails(query="is:unread newer_than:1d", max_results=5)
    important = []
    if isinstance(emails, dict) and not emails.get("error"):
        for m in emails.get("messages", [])[:5]:
            important.append(
                {
                    "from": m.get("from"),
                    "subject": m.get("subject"),
                    "date": m.get("date"),
                }
            )

    # Weather
    weather = get_weather(location=location, days=1)

    return {
        "date": now.strftime("%A, %B %d, %Y"),
        "time": now.strftime("%I:%M %p WAT"),
        "weather": weather,
        "calendar": events,
        "unread_emails": important,
    }
