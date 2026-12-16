"""Append-only audit log of admin actions."""


class AuditLog:
    def __init__(self):
        self.entries = []

    def record(self, user_id, action, outcome, **details):
        entry = {"user_id": user_id, "action": action, "outcome": outcome}
        entry.update(details)
        self.entries.append(entry)
        return entry
