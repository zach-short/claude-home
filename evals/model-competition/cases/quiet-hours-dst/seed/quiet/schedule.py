"""Answer "is anything blocked at this instant?" for a list of rules."""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

STEP = timedelta(minutes=1)
HORIZON = timedelta(days=8)


@lru_cache(maxsize=4096)
def _day_offset(tz_name, year, month, day):
    """UTC offset of a local day. Cached: the apps call us many times a minute."""
    tz = ZoneInfo(tz_name)
    midnight = datetime(year, month, day, tzinfo=tz)
    return midnight.utcoffset()


def _local(instant, tz_name):
    """Weekday and minute of the day on the local wall clock."""
    instant = instant.astimezone(timezone.utc)
    rough = instant.astimezone(ZoneInfo(tz_name))
    offset = _day_offset(tz_name, rough.year, rough.month, rough.day)
    wall = (instant + offset).replace(tzinfo=None)
    return wall.weekday(), wall.hour * 60 + wall.minute


def _rule_active(rule, weekday, minute):
    if not rule.overnight:
        return weekday in rule.days and rule.start <= minute < rule.end
    if minute >= rule.start:
        return weekday in rule.days
    if minute < rule.end:
        return weekday in rule.days
    return False


def active_rules(rules, instant, tz_name):
    """Names of the rules in force at an aware instant, in rule order."""
    if instant.tzinfo is None:
        raise ValueError("instant must be timezone-aware")
    weekday, minute = _local(instant, tz_name)
    return [r.name for r in rules if _rule_active(r, weekday, minute)]


def is_blocked(rules, instant, tz_name):
    return bool(active_rules(rules, instant, tz_name))


def next_change(rules, instant, tz_name):
    """First whole UTC minute after `instant` where is_blocked changes, or None within 8 days."""
    if instant.tzinfo is None:
        raise ValueError("instant must be timezone-aware")
    t = instant.astimezone(timezone.utc).replace(second=0, microsecond=0)
    state = is_blocked(rules, t, tz_name)
    end = t + HORIZON
    while t < end:
        t += STEP
        if is_blocked(rules, t, tz_name) != state:
            return t
    return None
