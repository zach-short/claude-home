"""Crash points: named places where the chaos rig can kill a node.

A node calls `crash.hit(name, job_id)` at each point listed in POINTS. In the app and
on the mini the object is NO_CRASH and nothing happens. In the rig, `hit` may raise
SimulatedCrash. The rig then throws the node object away (all memory is lost), and
later builds a new node from the same state folder. Files written before the crash
stay; nothing else does.
"""
from collections import Counter

POINTS = (
    "phone.before_send",      # the phone is about to send a job to the mini
    "phone.after_send",       # the phone has just sent a job to the mini
    "phone.result_received",  # a result arrived on the phone; nothing about it is stored yet
    "phone.result_stored",    # the result is stored on the phone; nothing has been sent about it
    "mini.request_received",  # a job request arrived on the mini; nothing about it is stored yet
    "mini.before_effect",     # the mini is about to perform the job's side effect
    "mini.after_effect",      # the side effect call returned; its result is not stored yet
    "mini.result_stored",     # the result is stored on the mini; it is not sent yet
)


class SimulatedCrash(BaseException):
    """The process died at a crash point.

    It derives from BaseException so that ordinary `except Exception` handling does
    not swallow it. Never catch it.
    """


class CrashPoints:
    def __init__(self, rng=None, rate=0.0):
        self.rng = rng
        self.rate = rate
        self.armed = {}
        self.hits = Counter()

    def arm(self, name, on_hit=1):
        """Crash on the on_hit-th hit of `name` from now."""
        if name not in POINTS:
            raise ValueError(f"unknown crash point {name}")
        self.armed[name] = self.hits[name] + on_hit

    def hit(self, name, job_id=None):
        self.hits[name] += 1
        if self.armed.get(name) == self.hits[name]:
            del self.armed[name]
            raise SimulatedCrash(name)
        if self.rate and self.rng is not None and self.rng.random() < self.rate:
            raise SimulatedCrash(name)


class _NoCrash:
    def hit(self, name, job_id=None):
        return None


NO_CRASH = _NoCrash()
