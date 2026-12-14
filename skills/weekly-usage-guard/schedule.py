"""Decide the next weekly guard step from one sample and the previous stop boundary."""

import json
import math
import sys


POLL = 180
CAP = 95


def _number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def decide(now, read_at, weekly_all, weekly_fable, reset_at, held_until=None):
    """Times are Unix seconds. Null means unknown, except a null hold means no stop."""
    if not _number(now) or now < 0:
        raise ValueError("Invalid current time")
    for time in (read_at, reset_at, held_until):
        if time is not None and (not _number(time) or time < 0):
            raise ValueError("Invalid timestamp")
    windows = (weekly_all, weekly_fable)
    for value in windows:
        if value is not None and (not _number(value) or not 0 <= value <= 100):
            raise ValueError("Invalid weekly percentage")

    fresh = read_at is not None and now - POLL <= read_at <= now
    future = reset_at if fresh and reset_at is not None and reset_at > now else 0
    action = "watch" if held_until is None else "hold"
    if fresh and any(value is not None and value >= CAP for value in windows):
        action = "stop"
        if held_until is None or held_until <= now:
            held_until = future
    elif held_until == 0:
        # Learning a reset time cannot prove that an unknown reset has passed.
        held_until = future
    elif (held_until is not None and future and read_at >= held_until
          and all(value is not None and value < CAP for value in windows)):
        action, held_until = "resume", None
    return {"action": action, "held_until": held_until, "retry_in": POLL}


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate field")
    return data


def main():
    try:
        sample = json.load(sys.stdin, object_pairs_hook=_unique)
        result = decide(**sample)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
