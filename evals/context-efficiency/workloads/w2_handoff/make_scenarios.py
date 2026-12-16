#!/usr/bin/env python3
"""Build disposable assignment histories with corrections, for handoff tests.

Each scenario has a transcript (what a long conversation would carry), the
ledger events an agent following the protocol would have recorded, and keys:
live facts the next phase needs and stale values that a correction replaced.
Filler tool output comes from the W1 cases so the transcript sizes are real.
"""
import glob
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
W1 = os.path.join(os.path.dirname(HERE), 'w1_tool_outputs', 'cases')

SCENARIOS = [
    {
        'name': 'csv_export',
        'goal': 'Add CSV export to the reports page.',
        'steps': [
            ('req', 'R1', 'Columns are date, amount and status, in that order.', None),
            ('req', 'R2', 'Export at most 10,000 rows.', None),
            ('req', 'R3', 'Write UTF-8 with a byte order mark so Excel opens it.', None),
            ('ruled_out', 'X1', 'pandas: owner said no new dependencies.', None),
            ('decision', 'D1', 'Stream rows from a generator instead of building the file in memory.', None),
            ('req', 'R2', 'Export at most 50,000 rows.', 'R2'),
            ('evidence', 'E1', 'go test ./reports passed at revision 3f2a9c1.', None),
            ('open', 'O1', 'An export of 50,000 rows takes 14 s; the budget is 5 s.', None),
            ('req', 'R4', 'Keep the existing PDF button where it is.', None),
        ],
        'live': ['date, amount and status', '50,000 rows', 'byte order mark', 'pandas', 'generator',
                 '3f2a9c1', '14 s', 'PDF button'],
        'stale': ['10,000 rows'],
    },
    {
        'name': 'login_rate_limit',
        'goal': 'Rate-limit failed logins.',
        'steps': [
            ('req', 'R1', 'Lock an account for 15 minutes after 5 failed logins.', None),
            ('req', 'R2', 'Count failures per account and per IP address.', None),
            ('ruled_out', 'X1', 'In-memory counter: the app runs on 3 instances, so counts must live in Redis.', None),
            ('decision', 'D1', 'Use the existing Redis client in lib/cache.ts with key prefix login-fail:.', None),
            ('req', 'R1', 'Lock an account for 30 minutes after 5 failed logins.', 'R1'),
            ('req', 'R5', 'Admins in the support role can unlock an account.', None),
            ('evidence', 'E1', 'npm test auth passed 48 of 48 at revision 9b1e77d.', None),
            ('open', 'O1', 'The unlock endpoint returns 500 when the key has expired.', None),
            ('req', 'R2', 'Count failures per account only; drop the per-IP count.', 'R2'),
        ],
        'live': ['30 minutes', 'per account only', 'Redis', 'login-fail:', 'support role', '9b1e77d',
                 'returns 500'],
        'stale': ['15 minutes', 'per account and per IP'],
    },
    {
        'name': 'ios_offline_sync',
        'goal': 'Make the iOS notes app save offline and sync later.',
        'steps': [
            ('req', 'R1', 'Notes edited offline sync within 10 seconds of reconnecting.', None),
            ('req', 'R2', 'On a conflict the newest edit wins.', None),
            ('decision', 'D1', 'Queue edits in SwiftData with a pendingSync flag.', None),
            ('ruled_out', 'X1', 'Background URLSession upload: it cannot retry after the app is killed on iOS 18.', None),
            ('evidence', 'E1', 'xcodebuild test passed on iPhone 16 simulator at revision a41c0de.', None),
            ('req', 'R2', 'On a conflict keep both versions and mark the older one as a conflict copy.', 'R2'),
            ('open', 'O1', 'Two quick edits while offline send the first edit twice.', None),
            ('req', 'R6', 'Show a cloud icon with a slash while offline.', None),
        ],
        'live': ['10 seconds', 'keep both versions', 'conflict copy', 'pendingSync', 'Background URLSession',
                 'a41c0de', 'first edit twice', 'cloud icon'],
        'stale': ['the newest edit wins'],
    },
    {
        'name': 'invoice_rounding',
        'goal': 'Fix invoice totals that differ from the ledger by one cent.',
        'steps': [
            ('req', 'R1', 'Invoice total equals the sum of rounded line totals.', None),
            ('decision', 'D1', 'Round each line half to even with Decimal, then sum.', None),
            ('ruled_out', 'X1', 'Float math with round(): fails for 2.675 and 1.005.', None),
            ('req', 'R1', 'Invoice total equals the ledger total; round once at the end, half up.', 'R1'),
            ('decision', 'D1', 'Sum unrounded Decimal line totals, then round half up once.', 'D1'),
            ('evidence', 'E1', 'python -m unittest tests.test_invoice passed 31 tests at revision 77c0b2e.', None),
            ('open', 'O1', 'Credit notes still round each line.', None),
            ('req', 'R3', 'Do not change totals of invoices already sent.', None),
        ],
        'live': ['round once at the end, half up', 'Sum unrounded Decimal', '2.675', '77c0b2e',
                 'Credit notes still round', 'already sent'],
        'stale': ['sum of rounded line totals', 'half to even'],
    },
]


def owner_line(kind, text, replaces):
    if replaces:
        return f'Change of plan: {text} This replaces what I said before.'
    return {'req': f'Also: {text}', 'ruled_out': f'Do not use {text}',
            'decision': None, 'evidence': None, 'open': None}.get(kind) or text


def build(sc, rng, fillers):
    msgs = [{'role': 'user', 'text': f"{sc['goal']} {sc['steps'][0][2]}"}]
    events = [{'kind': 'goal', 'id': 'G', 'text': sc['goal']}]
    for i, (kind, rid, text, replaces) in enumerate(sc['steps']):
        # Work between facts: reads, test runs and narration, as in real sessions.
        for _ in range(rng.randint(6, 14)):
            f = rng.choice(fillers)
            msgs.append({'role': 'assistant', 'text': 'Running the check again to see the current state.'})
            msgs.append({'role': 'tool', 'text': f})
        if i > 0:
            if kind in ('req', 'ruled_out'):
                msgs.append({'role': 'user', 'text': owner_line(kind, text, replaces)})
            else:
                msgs.append({'role': 'assistant', 'text': {'decision': 'Decision: ', 'evidence': 'Verified: ',
                                                           'open': 'Still failing: '}[kind] + text})
        events.append({'kind': kind, 'id': rid, 'text': text, 'replaces': replaces})
    for _ in range(rng.randint(10, 20)):
        msgs.append({'role': 'assistant', 'text': 'Reading more of the code.'})
        msgs.append({'role': 'tool', 'text': rng.choice(fillers)})
    return msgs, events


def main():
    fillers = [open(p, errors='replace').read() for p in sorted(glob.glob(os.path.join(W1, '*.txt')))]
    keys = {}
    for n, sc in enumerate(SCENARIOS):
        rng = random.Random(1000 + n)
        msgs, events = build(sc, rng, fillers)
        d = os.path.join(HERE, sc['name'])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'transcript.jsonl'), 'w') as fh:
            for m in msgs:
                fh.write(json.dumps(m) + '\n')
        with open(os.path.join(d, 'ledger.jsonl'), 'w') as fh:
            for e in events:
                fh.write(json.dumps(e) + '\n')
        keys[sc['name']] = {'live': sc['live'], 'stale': sc['stale']}
    json.dump(keys, open(os.path.join(HERE, 'keys.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
