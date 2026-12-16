"""The phone side: jobs that the user starts, waiting to run on the Mac mini.

State lives in `<state_dir>/queue.json`, so jobs survive the app being killed:

    {"version": 1,
     "jobs": [{"id": "...", "kind": "send_email", "payload": {...},
               "status": "queued" | "sent", "attempts": 0, "last_sent": null}],
     "results": [{"job_id": "...", "kind": "send_email", "result": {...}}]}

`results` holds results that the app has not read yet (see take_results).
"""
import uuid
from pathlib import Path

from .contract import MINI
from .crash import NO_CRASH
from .store import read_json, write_json

RETRY_AFTER = 8  # ticks without a result before the phone sends a job again


class PhoneQueue:
    def __init__(self, state_dir, net, crash=NO_CRASH):
        self.path = Path(state_dir) / "queue.json"
        self.net = net
        self.crash = crash
        data = read_json(self.path, {"version": 1, "jobs": [], "results": []})
        self.jobs = data["jobs"]
        self.results = data["results"]
        self.inflight = {}  # msg_id -> job id, to match a result with its job

    def _save(self):
        write_json(self.path, {"version": 1, "jobs": self.jobs, "results": self.results})

    # -- app API -----------------------------------------------------------
    def submit(self, kind, payload):
        """Store a new job and return its id. Sending happens in tick()."""
        job = {"id": uuid.uuid4().hex, "kind": kind, "payload": payload,
               "status": "queued", "attempts": 0, "last_sent": None}
        self.jobs.append(job)
        self._save()
        return job["id"]

    def take_results(self):
        """Results that arrived since the last call, oldest first. Each is returned once."""
        out = self.results
        if out:
            self.results = []
            self._save()
        return out

    def pending(self):
        """Ids of jobs that do not have a result yet."""
        return [j["id"] for j in self.jobs]

    # -- driven by the run loop --------------------------------------------
    def tick(self, now):
        for job in list(self.jobs):
            due = job["status"] == "queued" or now - job["last_sent"] >= RETRY_AFTER
            if not due:
                continue
            msg_id = uuid.uuid4().hex
            self.inflight[msg_id] = job["id"]
            job["status"] = "sent"
            job["attempts"] += 1
            job["last_sent"] = now
            self._save()
            self.crash.hit("phone.before_send", job["id"])
            self.net.send(MINI, {"type": "run", "msg_id": msg_id,
                                 "kind": job["kind"], "payload": job["payload"]})
            self.crash.hit("phone.after_send", job["id"])

    def handle(self, message, now):
        if message.get("type") != "result":
            return
        job_id = self.inflight.pop(message.get("msg_id"), None)
        self.crash.hit("phone.result_received", job_id)
        if job_id is None:
            return  # a result for a send we no longer track
        job = next((j for j in self.jobs if j["id"] == job_id), None)
        if job is None:
            return
        self.jobs.remove(job)
        self.results.append({"job_id": job_id, "kind": job["kind"], "result": message["result"]})
        self._save()
        self.crash.hit("phone.result_stored", job_id)
