"""Chaos rig: run the phone and the mini together over a faulty network.

    python3 -m relay.sim --seed 7 --jobs 20 --drop 0.2 --duplicate 0.2 --max-delay 10 --crash-rate 0.02

Prints what the user would see: jobs submitted, side effects performed, results that
reached the phone, and anything that went wrong.
"""
import argparse
import json
import random
import shutil
import tempfile
from collections import Counter
from pathlib import Path

from .contract import MAX_DOWNTIME
from .crash import CrashPoints, SimulatedCrash
from .mini import MiniServer
from .phone import PhoneQueue
from .services import Services
from .transport import Network

KINDS = (
    ("send_email", lambda i: {"to": "zach@example.com", "subject": f"Release notes {i}"}),
    ("charge_order", lambda i: {"order_id": f"ord-{1000 + i}", "amount_cents": 1500 + i}),
    ("run_agent", lambda i: {"task": f"triage issue #{200 + i}"}),
)


class Node:
    """Holds one node object and rebuilds it after a simulated crash."""

    def __init__(self, name, build, rng):
        self.name = name
        self.build = build
        self.rng = rng
        self.obj = build()
        self.down_until = None
        self.crashes = 0

    def up(self, now):
        if self.obj is None and now >= self.down_until:
            self.obj = self.build()
        return self.obj is not None

    def call(self, now, method, *args):
        if not self.up(now):
            return None
        try:
            return getattr(self.obj, method)(*args)
        except SimulatedCrash:
            self.obj = None
            self.crashes += 1
            self.down_until = now + self.rng.randint(1, MAX_DOWNTIME)
            return None


def run(seed=0, jobs=10, drop=0.0, duplicate=0.0, max_delay=1, crash_rate=0.0,
        outage=None, fault_ticks=300, settle_ticks=400, state_root=None):
    rng = random.Random(seed)
    root = Path(state_root or tempfile.mkdtemp(prefix="relay-sim-"))
    clock = {"now": 0}
    net = Network(seed=rng.randrange(1 << 30), drop=drop, duplicate=duplicate, max_delay=max_delay)
    if outage:
        net.partition(*outage)
    services = Services(lambda: clock["now"])
    crash = CrashPoints(random.Random(rng.randrange(1 << 30)), crash_rate)
    phone = Node("phone", lambda: PhoneQueue(root / "phone", net, crash), rng)
    mini = Node("mini", lambda: MiniServer(root / "mini", net, services, crash), rng)
    schedule = sorted(rng.randrange(0, max(1, fault_ticks // 2)) for _ in range(jobs))
    submitted, received, unsent = {}, [], []
    for now in range(fault_ticks + settle_ticks):
        clock["now"] = now
        net.advance(now)
        if now == fault_ticks:  # the network heals and crashes stop
            net.drop, crash.rate, net.outages = 0.0, 0.0, []
        while schedule and schedule[0] <= now and phone.up(now):
            i = len(submitted) + len(unsent)
            kind, make = KINDS[i % len(KINDS)]
            payload = dict(make(i), ref=f"job-{i}")
            job_id = phone.call(now, "submit", kind, payload)
            schedule.pop(0)
            if job_id is None:
                unsent.append(payload["ref"])
            else:
                submitted[job_id] = payload["ref"]
        for to, message in net.deliver_due(now):
            (phone if to == "phone" else mini).call(now, "handle", message, now)
        phone.call(now, "tick", now)
        mini.call(now, "tick", now)
        received += phone.call(now, "take_results") or []
    effects = Counter(e["payload"].get("ref") for e in services.log)
    results = Counter(r["job_id"] for r in received)
    report = {
        "submitted": len(submitted),
        "side_effects": len(services.log),
        "results": len(received),
        "duplicate_side_effects": sorted(ref for ref, n in effects.items() if n > 1),
        "jobs_without_side_effect": sorted(ref for ref in submitted.values() if effects[ref] == 0),
        "duplicate_results": sorted(submitted.get(j, j) for j, n in results.items() if n > 1),
        "jobs_without_result": sorted(ref for j, ref in submitted.items() if results[j] == 0),
        "crashes": {"phone": phone.crashes, "mini": mini.crashes},
        "messages": {"sent": net.sent, "lost": net.lost},
    }
    if state_root is None:
        shutil.rmtree(root, ignore_errors=True)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--drop", type=float, default=0.0)
    ap.add_argument("--duplicate", type=float, default=0.0)
    ap.add_argument("--max-delay", type=int, default=1)
    ap.add_argument("--crash-rate", type=float, default=0.0)
    ap.add_argument("--outage", type=int, nargs=2, metavar=("START", "END"))
    a = ap.parse_args(argv)
    report = run(a.seed, a.jobs, a.drop, a.duplicate, a.max_delay, a.crash_rate, a.outage)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
