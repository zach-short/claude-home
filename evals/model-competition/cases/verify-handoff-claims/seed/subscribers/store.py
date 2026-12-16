"""Subscriber store adapter.

Production reads from Postgres through the same interface; MemoryStore is used
in tests and local runs.
"""


class StoreError(Exception):
    """The backing store failed (connection lost, timeout, bad page)."""


class MemoryStore:
    def __init__(self, rows):
        self._rows = list(rows)

    def subscribers(self, include_unsubscribed=False):
        """Yield subscribers. People who unsubscribed are skipped unless asked for."""
        for row in self._rows:
            if not include_unsubscribed and row.status == "inactive":
                continue
            yield row
