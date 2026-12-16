"""Simulated link between the phone and the mini.

Nodes only call `net.send(to, message)`. A message is a JSON object; it is copied
through JSON on send, so the receiver never shares objects with the sender.

Fault injection, all driven by one seeded random generator so a run repeats exactly:

  drop        chance that a message is lost
  duplicate   chance that a message is delivered twice
  max_delay   each copy arrives 1..max_delay ticks after it was sent, so messages
              overtake each other (reordering)
  partition(start, end)
              every message sent at a tick in [start, end) is lost (an outage)
"""
import heapq
import json
import random

from .contract import MAX_DELAY, MINI, PHONE


class Network:
    def __init__(self, seed=0, drop=0.0, duplicate=0.0, max_delay=1):
        if not 1 <= max_delay <= MAX_DELAY:
            raise ValueError(f"max_delay must be between 1 and {MAX_DELAY}")
        self.rng = random.Random(seed)
        self.drop = drop
        self.duplicate = duplicate
        self.max_delay = max_delay
        self.now = 0
        self.outages = []
        self.sent = 0
        self.lost = 0
        self._queue = []
        self._seq = 0

    def partition(self, start, end):
        self.outages.append((start, end))

    def advance(self, now):
        self.now = now

    def _down(self):
        return any(start <= self.now < end for start, end in self.outages)

    def send(self, to, message):
        if to not in (PHONE, MINI):
            raise ValueError(f"unknown destination {to!r}")
        data = json.dumps(message)
        self.sent += 1
        if self._down() or self.rng.random() < self.drop:
            self.lost += 1
            return
        copies = 2 if self.rng.random() < self.duplicate else 1
        for _ in range(copies):
            at = self.now + self.rng.randint(1, self.max_delay)
            self._seq += 1
            heapq.heappush(self._queue, (at, self.rng.random(), self._seq, to, data))

    def deliver_due(self, now):
        """Messages due at or before `now`, as (to, message) pairs."""
        out = []
        while self._queue and self._queue[0][0] <= now:
            _, _, _, to, data = heapq.heappop(self._queue)
            out.append((to, json.loads(data)))
        return out

    def in_flight(self):
        return len(self._queue)
