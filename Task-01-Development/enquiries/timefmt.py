"""Times are stored in UTC and shown in UK time."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    UK = ZoneInfo("Europe/London")
except ZoneInfoNotFoundError:  # Windows without the tzdata package
    UK = timezone.utc


def uk_time(value):
    moment = datetime.fromisoformat(value).astimezone(UK)
    return f"{moment.day} {moment:%b %Y, %H:%M}"


def age(value):
    seconds = (datetime.now(timezone.utc) - datetime.fromisoformat(value)).total_seconds()
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            count = int(seconds // size)
            return f"{count} {unit}{'' if count == 1 else 's'}"
    return "under a minute"


def init_app(app):
    app.jinja_env.filters["uk_time"] = uk_time
    app.jinja_env.filters["age"] = age
