#!/usr/bin/env python3
"""A small append-only record of an assignment's state, and the capsule made from it.

The transcript of a long assignment holds the goal, every correction, every
decision and the evidence, mixed with hundreds of thousands of tokens of tool
output. A fresh worker, a reviewer or a resumed session needs only the current
state. Agents append one line per fact as the fact appears; the capsule renders
the live state, with replaced facts removed. Plain JSONL and a CLI, so any
model or harness can write and read it.

  task_ledger.py [--file PATH] add <kind> <id> <text> [--replaces ID] [--key PHRASE]
  task_ledger.py [--file PATH] close <id> [--note TEXT]
  task_ledger.py [--file PATH] capsule [--max-chars N]
  task_ledger.py [--file PATH] check <handoff.md>

Kinds: goal, req, decision, ruled_out, evidence, open, file, note.
Default file: $TASK_LEDGER or ./.task-ledger.jsonl
"""
import argparse
import datetime
import json
import os
import re
import sys

KINDS = ('goal', 'req', 'decision', 'ruled_out', 'evidence', 'open', 'file', 'note')
TITLES = {
    'goal': 'Goal', 'req': 'Requirements (current)', 'decision': 'Decisions',
    'ruled_out': 'Ruled out (do not retry)', 'open': 'Open problems', 'evidence': 'Evidence',
    'file': 'Files touched', 'note': 'Notes',
}


def path_of(arg):
    return arg or os.environ.get('TASK_LEDGER') or '.task-ledger.jsonl'


def load(path):
    if not os.path.exists(path):
        return []
    events = []
    with open(path) as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except ValueError:
                sys.exit(f'{path}:{n}: not JSON; the ledger is append-only, fix that line by hand')
    return events


def state(events):
    """Fold events into the live state. A later event with the same id, or one
    that names an id in `replaces`, supersedes the earlier one."""
    live = {}
    order = []
    replaced = {}
    for e in events:
        kind = e.get('kind')
        if kind == 'close':
            if e.get('id') in live:
                live[e['id']]['closed'] = e.get('note') or 'closed'
            continue
        rid = e.get('id') or f'{kind}{len(order)}'
        target = e.get('replaces')
        if target and target in live and target != rid:
            replaced[target] = rid
            live.pop(target)
            order.remove(target)
        if rid in live:
            replaced.setdefault(rid + '@old', rid)
            order.remove(rid)
        live[rid] = dict(e, id=rid)
        order.append(rid)
    return [live[i] for i in order], replaced


def capsule(events, max_chars=6000):
    items, replaced = state(events)
    lines = ['# Task capsule', '',
             'Current state of the assignment. Replaced facts are left out; the full',
             'ledger and transcript stay available if something is missing.', '']
    for kind in ('goal', 'req', 'decision', 'ruled_out', 'open', 'evidence', 'file', 'note'):
        rows = [i for i in items if i.get('kind') == kind and not (kind == 'open' and i.get('closed'))]
        if not rows:
            continue
        lines.append(f'## {TITLES[kind]}')
        for i in rows:
            mark = ' (changed)' if any(v == i['id'] for v in replaced.values()) else ''
            lines.append(f"- {i['id']}{mark}: {i.get('text', '').strip()}")
        lines.append('')
    closed = [i for i in items if i.get('kind') == 'open' and i.get('closed')]
    if closed:
        lines.append('## Resolved')
        lines.extend(f"- {i['id']}: {i.get('closed')}" for i in closed)
        lines.append('')
    text = '\n'.join(lines)
    if len(text) > max_chars:
        text = text[:max_chars] + '\n[capsule cut; read the ledger]\n'
    return text


def check(events, handoff):
    """Report live facts that a free-form handoff omits. A fact is present when
    its id or its key phrase (or, without a key, its text) appears."""
    items, _ = state(events)
    norm = lambda t: re.sub(r'\s+', ' ', t.lower())
    h = norm(handoff)
    missing = []
    for i in items:
        if i.get('kind') not in ('goal', 'req', 'ruled_out', 'open') or i.get('closed'):
            continue
        key = norm(i.get('key') or i.get('text', ''))
        if re.search(r'\b' + re.escape(i['id'].lower()) + r'\b', h) or key in h:
            continue
        missing.append(i)
    return missing


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--file')
    sub = ap.add_subparsers(dest='cmd', required=True)
    a_ = sub.add_parser('add')
    a_.add_argument('kind', choices=KINDS)
    a_.add_argument('id')
    a_.add_argument('text')
    a_.add_argument('--replaces')
    a_.add_argument('--key')
    c_ = sub.add_parser('close')
    c_.add_argument('id')
    c_.add_argument('--note')
    k_ = sub.add_parser('capsule')
    k_.add_argument('--max-chars', type=int, default=6000)
    h_ = sub.add_parser('check')
    h_.add_argument('handoff')
    a = ap.parse_args(argv)
    path = path_of(a.file)
    if a.cmd in ('add', 'close'):
        e = {'at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
        if a.cmd == 'add':
            e.update(kind=a.kind, id=a.id, text=a.text)
            if a.replaces:
                e['replaces'] = a.replaces
            if a.key:
                e['key'] = a.key
        else:
            e.update(kind='close', id=a.id, note=a.note)
        with open(path, 'a') as fh:
            fh.write(json.dumps(e) + '\n')
        return 0
    events = load(path)
    if a.cmd == 'capsule':
        print(capsule(events, a.max_chars))
        return 0
    missing = check(events, open(a.handoff).read())
    for i in missing:
        print(f"missing {i['kind']} {i['id']}: {i.get('text', '')}")
    print('handoff complete' if not missing else f'{len(missing)} live facts missing')
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
