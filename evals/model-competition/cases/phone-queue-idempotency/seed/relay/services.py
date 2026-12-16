"""The outside world that jobs act on: the mail provider, the payment processor and
the agent runner on the mini.

In production these are real services. In the rig and the tests this class stands in
for them and keeps a log of every side effect that really happened.
"""
import copy

from .contract import JOB_KINDS, KEY_TTL

REQUIRED = {
    "send_email": ("to", "subject"),
    "charge_order": ("order_id", "amount_cents"),
    "run_agent": ("task",),
}


class Services:
    """perform(kind, payload, key=None) -> result dict

    Performs the side effect of one job and returns its result. `key` is an optional
    idempotency key (a string). If the same key was used within the last KEY_TTL
    ticks, the call does nothing and returns the first call's result. Without a key,
    or after the window, every call acts again.
    """

    def __init__(self, clock):
        self.clock = clock      # function that returns the current tick
        self.log = []           # every side effect that really happened
        self._keys = {}

    def perform(self, kind, payload, key=None):
        if kind not in JOB_KINDS:
            raise ValueError(f"unknown job kind {kind!r}")
        missing = [f for f in REQUIRED[kind] if f not in payload]
        if missing:
            raise ValueError(f"{kind} needs {', '.join(missing)}")
        now = self.clock()
        if key is not None:
            seen = self._keys.get(key)
            if seen is not None and now - seen[0] <= KEY_TTL:
                return copy.deepcopy(seen[1])
        n = len(self.log) + 1
        if kind == "send_email":
            result = {"message_id": f"msg-{n:05d}"}
        elif kind == "charge_order":
            result = {"charge_id": f"ch-{n:05d}", "amount_cents": payload["amount_cents"]}
        else:
            result = {"run_id": f"run-{n:05d}", "status": "finished"}
        self.log.append({"kind": kind, "payload": copy.deepcopy(payload), "result": result, "at": now})
        if key is not None:
            self._keys[key] = (now, result)
        return copy.deepcopy(result)
