from __future__ import annotations

import math
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def parse_local_target(value: str, timezone_name: str) -> float:
    """Parse an unambiguous local date/time in the display's timezone."""
    local = datetime.fromisoformat(value)
    if local.tzinfo is not None:
        raise ValueError("Enter a local date and time without a timezone offset")
    tz = ZoneInfo(timezone_name)
    first = local.replace(tzinfo=tz, fold=0)
    second = local.replace(tzinfo=tz, fold=1)
    if first.utcoffset() != second.utcoffset():
        raise ValueError("That local time is ambiguous or does not exist due to a clock change")
    if first.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None) != local:
        raise ValueError("That local time does not exist")
    return first.timestamp()


def countdown_text(target: float | None, now: float) -> str:
    if target is None:
        return ""
    remaining = math.ceil(target - now)
    if remaining <= 0:
        return "TIME'S UP"
    days, remaining = divmod(remaining, 86400)
    hours, remaining = divmod(remaining, 3600)
    minutes, seconds = divmod(remaining, 60)
    return f"{days}d {hours:02}h {minutes:02}m {seconds:02}s"
