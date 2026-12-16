"""Rule parsing. A rule is a set of start days plus a local start and end time."""
import json
from dataclasses import dataclass

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


@dataclass(frozen=True)
class Rule:
    name: str
    days: frozenset  # weekday numbers the rule starts on, Monday is 0
    start: int  # minutes after local midnight
    end: int  # minutes after local midnight; end <= start runs past midnight

    @property
    def overnight(self):
        return self.end <= self.start


def parse_time(text):
    try:
        hours, minutes = text.split(":")
        h, m = int(hours), int(minutes)
    except (AttributeError, ValueError):
        raise ValueError(f"invalid time {text!r}; use HH:MM") from None
    if not (0 <= h <= 23 and 0 <= m <= 59) or len(minutes) != 2:
        raise ValueError(f"invalid time {text!r}; use HH:MM")
    return h * 60 + m


def parse_rule(data):
    if not isinstance(data, dict):
        raise ValueError("a rule must be an object")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a rule needs a name")
    days = data.get("days")
    if not isinstance(days, list) or not days:
        raise ValueError(f"rule {name!r} needs at least one day")
    numbers = set()
    for d in days:
        key = str(d).strip().lower()[:3]
        if key not in DAYS:
            raise ValueError(f"rule {name!r} has an unknown day {d!r}")
        numbers.add(DAYS.index(key))
    start, end = parse_time(data.get("start")), parse_time(data.get("end"))
    if start == end:
        raise ValueError(f"rule {name!r} starts and ends at the same time")
    return Rule(name=name.strip(), days=frozenset(numbers), start=start, end=end)


def load_rules(path):
    with open(path) as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("the rules file must hold a list")
    return [parse_rule(item) for item in data]
