#!/usr/bin/env python3
"""Replay measured sessions with counterfactual context and price the change.

Input is the same local logs as usage_ledger.py. For every real request the
replay keeps the request and its output, and changes only how much context it
carries. So a lever is credited only for context it removes, never for doing
less work. Costs are API price ratios from usage_ledger.PROFILES.

Levers (each can be switched on alone or together):
  prefix   Start sessions with a lean prefix of --prefix tokens instead of the
           measured first-request context. --prefix-scope workers|all.
  digest   Replace each tool output above --pass-chars with --digest-ratio of its
           size. A fraction --miss of digested outputs lose a needed fact; the
           replay then charges the full output again for the rest of the session
           and one extra request to read it.
  reset    When a session's context grows --reset-at tokens above its start (or
           its last reset or real compaction), restart from the prefix plus a
           capsule of --capsule tokens, then pay --rediscover tokens of fresh
           reading, --reorient output tokens and --reorient-requests extra reads.
  cache    Upper bound: no cache rebuilds (rebuild writes become reads).

  replay.py [--since DATE] [--engine claude|codex] [--levers prefix,digest,reset]
"""
import argparse
import bisect
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usage_ledger as U  # noqa: E402


def cost(w, inp, write, read, out):
    return inp * w['input'] + write * w['cache_write'] + read * w['cache_read'] + out * w['output']


def session_cost(s, w, a, levers):
    reqs = s.requests
    if not reqs:
        return 0.0, 0.0
    base = sum(cost(w, r.input, r.cache_write, r.cache_read, r.output) for r in reqs)
    times = [r.t for r in reqs]
    comp = sorted(s.compaction_times)
    n = len(reqs)
    removed = [0.0] * (n + 1)   # tokens removed from context at request i (difference array)
    misses = [0.0] * (n + 1)    # expected extra requests at i from digest misses

    def remove_from(i, tokens):
        if i >= n or tokens <= 0:
            return
        j = bisect.bisect_right(comp, reqs[i].t)
        end = bisect.bisect_right(times, comp[j]) if j < len(comp) else n
        removed[i] += tokens
        removed[end] -= tokens

    first = reqs[0].context
    prefix_cut = 0
    if 'prefix' in levers and (a.prefix_scope == 'all' or s.parent):
        prefix_cut = max(0, first - a.prefix)

    extra_write = 0.0
    if 'digest' in levers:
        for t, chars, name, _ in s.results:
            if chars <= a.pass_chars:
                continue
            i = bisect.bisect_right(times, t)
            saved = chars * (1 - a.digest_ratio) / 4
            # Expected value of a miss: the agent reads the full output again.
            remove_from(i, saved * (1 - a.miss))
            extra_write += chars / 4 * a.miss
            if i < n:
                misses[i] += a.miss   # one more request to read the full log

    out_extra = 0
    write_extra = extra_write
    running = 0.0
    total = 0.0
    offset = 0.0
    start = first - prefix_cut
    floor = start
    prev_ctx = None
    extra_read = 0.0
    ci = 0
    for i, r in enumerate(reqs):
        running += removed[i]
        compacted = False
        while ci < len(comp) and comp[ci] <= r.t:
            # A real compaction already shrank the context: the counterfactual
            # offset no longer applies, and growth restarts from here.
            ci += 1
            offset = 0.0
            floor = None
            compacted = True
        ctx = max(0.0, r.context - prefix_cut - running - offset)
        if floor is None:
            floor = ctx
        if 'reset' in levers and ctx - floor > a.reset_at:
            new_ctx = (a.prefix if prefix_cut else start) + a.capsule + a.rediscover
            offset += ctx - new_ctx
            ctx = new_ctx
            floor = new_ctx  # growth is measured from the restarted context
            write_extra += a.capsule + a.rediscover
            out_extra += a.reorient
            extra_read += a.reorient_requests * new_ctx
            prev_ctx = None
        # Split the new context into write and read like the original request:
        # its own new tokens are written, the rest is read from cache.
        own_new = r.input + r.cache_write
        if 'cache' in levers and prev_ctx is not None and not compacted and r.context >= reqs[i - 1].context:
            own_new = min(own_new, max(0.0, r.context - (reqs[i - 1].context if i else 0)))
        write = min(ctx, own_new)
        read = max(0.0, ctx - write)
        total += cost(w, 0, write, read, r.output)
        extra_read += misses[i] * ctx
        prev_ctx = ctx
    total += write_extra * w['cache_write'] + out_extra * w['output'] + extra_read * w['cache_read']
    return base, total


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--since', default='2026-11-16')
    ap.add_argument('--engine', default='claude', choices=['claude', 'codex'])
    ap.add_argument('--levers', default='prefix,digest,reset')
    ap.add_argument('--prefix', type=float, default=20000)
    ap.add_argument('--prefix-scope', default='workers', choices=['workers', 'all'])
    ap.add_argument('--pass-chars', type=int, default=4000)
    ap.add_argument('--digest-ratio', type=float, default=0.17)
    ap.add_argument('--miss', type=float, default=0.05)
    ap.add_argument('--reset-at', type=float, default=100000)
    ap.add_argument('--capsule', type=float, default=2000)
    ap.add_argument('--rediscover', type=float, default=30000)
    ap.add_argument('--reorient', type=float, default=3000)
    ap.add_argument('--reorient-requests', type=float, default=5,
                    help='extra requests after each reset, charged as reads of the new context')
    ap.add_argument('--profile', help='price profile from usage_ledger.PROFILES')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    since = datetime.fromisoformat(a.since).replace(tzinfo=timezone.utc).timestamp()
    if a.engine == 'claude':
        sessions = list(U.claude_sessions(os.path.expanduser('~/.claude/projects'), since))
        w = U.PROFILES[a.profile or 'opus-5.5']
    else:
        sessions = list(U.codex_sessions(os.path.expanduser('~/.codex/sessions'), since))
        w = U.PROFILES[a.profile or 'codex-assumed']
    levers = set(x for x in a.levers.split(',') if x)
    base = new = 0.0
    for s in sessions:
        b, c = session_cost(s, w, a, levers)
        base += b
        new += c
    res = {'engine': a.engine, 'levers': sorted(levers), 'sessions': len(sessions),
           'baseline_units': round(base), 'replay_units': round(new),
           'saving': round(1 - new / base, 4) if base else None,
           'params': {k: v for k, v in vars(a).items() if k not in ('json', 'since', 'engine', 'levers')}}
    print(json.dumps(res) if a.json else
          f"{a.engine:6} {','.join(sorted(levers)) or 'none':24} saving {res['saving']:.1%}  "
          f"({res['baseline_units']:,} -> {res['replay_units']:,} units)")
    return res


if __name__ == '__main__':
    main()
