"""Parse one line of an agent event log.

Each line of a log file is one JSON object. Only two kinds of event matter for
the usage report:

- a user line that is a real prompt starts a turn;
- an assistant line carries the token usage of one model reply.

Every other JSON object is ignored. A line that cannot be used is malformed;
the report counts it as skipped. README.md lists the exact rules.
"""
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple

TIMESTAMP = r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.[0-9]{1,9})?Z"
USAGE_FIELDS = (
    "input_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
    "output_tokens",
)


class Malformed(ValueError):
    """The line is not a usable event. The report counts it as skipped."""


@dataclass
class Prompt:
    session: str
    uuid: str


@dataclass
class Reply:
    session: str
    message_id: str
    model: str
    day: str
    usage: Tuple[int, int, int, int]


def _text(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value:
        raise Malformed(f"{key} must be a non-empty string")
    return value


def parse_day(stamp):
    """Return the UTC day of a timestamp such as 2026-11-03T22:15:09.120Z."""
    if not isinstance(stamp, str):
        raise Malformed("timestamp must be a string")
    match = re.compile(TIMESTAMP).fullmatch(stamp)
    if not match:
        raise Malformed(f"bad timestamp {stamp!r}")
    try:
        datetime(*(int(part) for part in match.groups()))
    except ValueError:
        raise Malformed(f"impossible timestamp {stamp!r}") from None
    return stamp[:10]


def parse_usage(usage):
    if not isinstance(usage, dict):
        raise Malformed("usage must be an object")
    values = []
    for field in USAGE_FIELDS:
        value = usage.get(field, 0)
        if type(value) is not int or value < 0:
            raise Malformed(f"{field} must be a whole number of zero or more")
        values.append(value)
    return tuple(values)


def is_prompt(message):
    """A user line is a prompt unless it only returns tool results."""
    content = message.get("content")
    if isinstance(content, str):
        return True
    if isinstance(content, list):
        return not any(isinstance(block, dict) and block.get("type") == "tool_result"
                       for block in content)
    raise Malformed("user content must be a string or a list")


def parse_line(text) -> Optional[object]:
    """Return a Prompt, a Reply or None for a line that does not matter.

    Raises Malformed for a line that cannot be used.
    """
    try:
        obj = json.loads(text)
    except ValueError:
        raise Malformed("not JSON") from None
    if not isinstance(obj, dict):
        raise Malformed("not a JSON object")
    kind = obj.get("type")
    if not isinstance(kind, str):
        raise Malformed("type must be a string")
    if kind == "user":
        session = _text(obj, "sessionId")
        uuid = _text(obj, "uuid")
        message = obj.get("message")
        if not isinstance(message, dict):
            raise Malformed("message must be an object")
        return Prompt(session, uuid) if is_prompt(message) else None
    if kind == "assistant":
        session = _text(obj, "sessionId")
        day = parse_day(obj.get("timestamp"))
        message = obj.get("message")
        if not isinstance(message, dict):
            raise Malformed("message must be an object")
        return Reply(
            session=session,
            message_id=_text(message, "id"),
            model=_text(message, "model"),
            day=day,
            usage=parse_usage(message.get("usage")),
        )
    return None
