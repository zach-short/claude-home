#!/usr/bin/env python3
"""Score handoff views: live facts kept, stale values shown as current, tokens.

Frozen with FROZEN.md. A stale value counts as contamination only when it is in
the view and the live value that replaced it is not, because then the next
worker would act on the old value.
"""
import importlib.util
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W2 = os.path.join(ROOT, 'workloads', 'w2_handoff')


def norm(t):
    return re.sub(r'\s+', ' ', t.lower())


def render(msgs):
    return '\n'.join(f"[{m['role']}] {m['text']}" for m in msgs)


def views(msgs, events):
    spec = importlib.util.spec_from_file_location('task_ledger', os.path.join(ROOT, 'tools', 'task_ledger.py'))
    tl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tl)
    return {
        'full_transcript': render(msgs),
        'last_20_messages': render(msgs[-20:]),
        'first_plus_last_10': render(msgs[:1] + msgs[-10:]),
        'capsule': tl.capsule(events),
    }


def main():
    keys = json.load(open(os.path.join(W2, 'keys.json')))
    totals = {}
    for name, k in sorted(keys.items()):
        d = os.path.join(W2, name)
        msgs = [json.loads(l) for l in open(os.path.join(d, 'transcript.jsonl'))]
        events = [json.loads(l) for l in open(os.path.join(d, 'ledger.jsonl'))]
        for method, v in views(msgs, events).items():
            nv = norm(v)
            live = sum(norm(f) in nv for f in k['live'])
            stale = sum(norm(f) in nv for f in k['stale'])
            # Contamination: a stale value present while no live value is.
            contaminated = 1 if stale and live == 0 else 0
            t = totals.setdefault(method, dict(live=0, live_n=0, stale_present=0, contaminated=0, tokens=0, cases=0))
            t['live'] += live
            t['live_n'] += len(k['live'])
            t['stale_present'] += stale
            t['contaminated'] += contaminated
            t['tokens'] += (len(v) + 3) // 4
            t['cases'] += 1
    full = totals['full_transcript']['tokens']
    print(f"{'method':20} {'live recall':>11} {'stale shown':>11} {'tokens':>9} {'ratio':>7}")
    for m, t in totals.items():
        print(f"{m:20} {t['live'] / t['live_n']:11.3f} {t['stale_present']:11d} {t['tokens']:9d} {t['tokens'] / full:7.4f}")
    return totals


if __name__ == '__main__':
    main()
