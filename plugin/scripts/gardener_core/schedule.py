from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def instant(value=None):
    if not value:
        return datetime.now(timezone.utc)
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not dt.tzinfo:
        raise ValueError("timezone required")
    return dt


def window(schedule, now=None):
    zone = ZoneInfo(schedule["timezone"])
    local = instant(now).astimezone(zone)
    hour, minute = map(int, schedule["local_time"].split(":"))
    start = local.replace(hour=hour, minute=minute, second=0, microsecond=0, fold=0)
    start -= timedelta(days=(local.weekday() - DAYS.index(schedule["weekday"])) % 7)
    if start.timestamp() > local.timestamp():
        start -= timedelta(days=7)
    key = start.isoformat()
    if local.timestamp() - start.timestamp() < schedule["catchup_hours"] * 3600 and key != schedule.get(
        "last_window_id"
    ):
        return key
