"""Read a folder of logs and count each model reply once.

A reply is streamed: the log can hold several copies of the same message id,
and a resumed session copies earlier messages into a new file. The ledger
keeps one entry per message id. README.md gives the rules.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import List, Optional, Tuple

from .events import Malformed, Prompt, Reply, parse_line

UNKNOWN_PROJECT = "(unknown)"


@dataclass
class Message:
    message_id: str
    session: str
    project: str
    turn: Optional[str]
    day: str
    model: str
    usage: Tuple[int, int, int, int]

    @property
    def total(self):
        return sum(self.usage)


@dataclass
class Ledger:
    files: int = 0
    lines: int = 0
    skipped: int = 0
    messages: List[Message] = field(default_factory=list)

    def find(self, message_id):
        for message in self.messages:
            if message.message_id == message_id:
                return message
        return None

    def add(self, reply, path, number):
        """Record one copy of a reply read from line `number` of `path`."""
        known = self.find(reply.message_id)
        if known is not None:
            if sum(reply.usage) > known.total:
                known.usage = reply.usage
            return
        self.messages.append(Message(
            message_id=reply.message_id,
            session=reply.session,
            project=project_for(path),
            turn=turn_at(path, number),
            day=reply.day,
            model=reply.model,
            usage=reply.usage,
        ))


def log_files(root):
    """Every .jsonl file under root, in order of relative path."""
    root = Path(root)
    found = [p for p in root.rglob("*.jsonl") if p.is_file()]
    return sorted(found, key=lambda p: p.relative_to(root).as_posix())


def project_for(path):
    """Last path component of the first cwd in the file."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict) and isinstance(obj.get("cwd"), str) and obj["cwd"]:
                return PurePosixPath(obj["cwd"]).name or obj["cwd"]
    return UNKNOWN_PROJECT


def turn_at(path, number):
    """The uuid of the last prompt above line `number` of the file, or None."""
    turn = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for index, line in enumerate(f, 1):
            if index >= number:
                break
            if not line.strip():
                continue
            try:
                event = parse_line(line)
            except Malformed:
                continue
            if isinstance(event, Prompt):
                turn = event.uuid
    return turn


def read_logs(root):
    ledger = Ledger()
    for path in log_files(root):
        ledger.files += 1
        with open(path, encoding="utf-8", errors="replace") as f:
            for number, line in enumerate(f, 1):
                if not line.strip():
                    continue
                ledger.lines += 1
                try:
                    event = parse_line(line)
                except Malformed:
                    ledger.skipped += 1
                    continue
                if event is None:
                    continue
                if isinstance(event, Reply):
                    ledger.add(event, path, number)
    return ledger
