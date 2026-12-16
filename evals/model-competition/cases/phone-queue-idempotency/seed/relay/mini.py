"""The Mac mini side: runs jobs from the phone and reports each result back.

`<state_dir>/status.json` holds counters for the menu bar dashboard.
"""
from pathlib import Path

from .contract import JOB_KINDS, PHONE
from .crash import NO_CRASH
from .store import read_json, write_json


class MiniServer:
    def __init__(self, state_dir, net, services, crash=NO_CRASH):
        self.state_dir = Path(state_dir)
        self.net = net
        self.services = services
        self.crash = crash
        self.status_path = self.state_dir / "status.json"
        self.status = read_json(self.status_path, {"executed": 0, "rejected": 0, "last_request": None})

    def handle(self, message, now):
        if message.get("type") != "run":
            return
        self.crash.hit("mini.request_received", None)
        kind = message.get("kind")
        if kind not in JOB_KINDS:
            result = {"error": f"unknown job kind {kind!r}"}
            self.status["rejected"] += 1
        else:
            self.crash.hit("mini.before_effect", None)
            result = self.services.perform(kind, message["payload"])
            self.crash.hit("mini.after_effect", None)
            self.status["executed"] += 1
        self.status["last_request"] = now
        write_json(self.status_path, self.status)
        self.crash.hit("mini.result_stored", None)
        self.net.send(PHONE, {"type": "result", "msg_id": message["msg_id"], "result": result})

    def tick(self, now):
        return None
