#!/usr/bin/env python3
"""Run a command, keep its full output on disk, and print a short digest.

Any agent that can run a shell command can use this: Claude, Codex, Gemini or a
plain script. The digest keeps the lines an agent acts on (errors, failures,
warnings, file:line locations, summaries, rare values) and collapses the
repetition around them. The full output is one read away at the printed path.

  ctx_digest.py run [--max-chars N] -- <command> [args...]
  ctx_digest.py file <path> [--exit N]
  <command> 2>&1 | ctx_digest.py stdin [--exit N]

Environment: CTX_LOG_DIR (default: $TMPDIR/ctx-logs), CTX_PASS_CHARS (outputs at or
below this size print unchanged, default 4000).
"""
import argparse
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

PASS_CHARS = int(os.environ.get('CTX_PASS_CHARS', '4000'))

SIGNAL = re.compile(
    r'(error|fail|panic|exception|traceback|fatal|warn|assert|denied|refused|timed? ?out|'
    r'not found|no such|undefined|cannot|can\'t|could not|unable|unexpected|invalid|missing|'
    r'conflict|abort|segfault|killed|expected|actual|\bgot\b|\bwant\b|!==|!=\s|mismatch|'
    r'not ok|✖|✗|\bFAIL|\bERR|\bE\d{3,}|\bdeprecat|unsupported|violat|overflow|leak)',
    re.I)
LOCATION = re.compile(r'[\w./\\-]+\.[A-Za-z]{1,6}:\d+(?::\d+)?')
SUMMARY = re.compile(
    r'(\b\d+ (passed|failed|tests?|errors?|warnings?|skipped|files? changed|insertions?|deletions?)\b|'
    r'^(ok|OK|FAILED|PASS|FAIL)\b|^Ran \d+|^ℹ (tests|pass|fail|skipped|todo|duration)|'
    r'\btotal\b|\bsummary\b)', re.I)
QUIET = re.compile(r'(\.\.\. ok$|^ok\b|^--- PASS|^=== RUN|^✔|^PASS\b|^\s*$)')
SHAPE_NUM = re.compile(r'\d+(\.\d+)?')
GREP_LINE = re.compile(r'^([^:\s][^:]*):(\d+):(.*)$')
PATHLIKE = re.compile(r'^[\w.@+~-]*[/.][\w./@+~-]*$')


def shape(line):
    return SHAPE_NUM.sub('#', line.strip())[:120]


# ------------------------------------------------------------ special forms

def json_digest(text):
    """Summarize a JSON document by its uniform arrays and their rare values."""
    try:
        doc = json.loads(text)
    except Exception:
        return None
    lines = []

    def arrays(node, path):
        if isinstance(node, list) and node and all(isinstance(x, dict) for x in node):
            yield path, node
        if isinstance(node, dict):
            for k, v in node.items():
                yield from arrays(v, f'{path}.{k}')
        elif isinstance(node, list):
            for i, v in enumerate(node[:50]):
                if not isinstance(v, dict):
                    break
                for k, w in v.items():
                    if isinstance(w, (list, dict)):
                        yield from arrays(w, f'{path}[].{k}')

    found = False
    for path, items in arrays(doc, '$'):
        found = True
        n = len(items)
        keys = collections.Counter(k for it in items for k in it)
        lines.append(f'{path}: {n} objects, fields: ' + ', '.join(f'{k}({c})' for k, c in keys.most_common(15)))
        rare_idx = set()
        for k in keys:
            vals = collections.Counter(json.dumps(it.get(k), sort_keys=True)[:60] for it in items)
            if 1 < len(vals) <= 12 or keys[k] < n:
                lines.append(f'  {k}: ' + ', '.join(f'{v} x{c}' for v, c in vals.most_common(12)))
                limit = max(3, n // 100)
                for i, it in enumerate(items):
                    if keys[k] < n and k in it and keys[k] <= limit:
                        rare_idx.add(i)
                    elif vals[json.dumps(it.get(k), sort_keys=True)[:60]] <= limit and len(vals) > 1:
                        rare_idx.add(i)
        for i in sorted(rare_idx)[:20]:
            lines.append(f'  rare [{i}]: ' + json.dumps(items[i], sort_keys=True)[:400])
        if not rare_idx:
            lines.append('  first: ' + json.dumps(items[0], sort_keys=True)[:300])
    if not found:
        return None
    return '\n'.join(lines)


def grep_digest(lines):
    """Group path:line:text output by path, keeping every path."""
    hits = [GREP_LINE.match(l) for l in lines if l.strip()]
    # A timestamp such as 16:37:12 also looks like path:line:text, so the first
    # field must look like a path.
    hits = [h if h and PATHLIKE.match(h.group(1)) and not h.group(1).isdigit() else None for h in hits]
    if not hits or sum(1 for h in hits if h) < 0.8 * len(hits) or len(hits) < 20:
        return None
    by = collections.OrderedDict()
    for h in hits:
        if h:
            by.setdefault(h.group(1), []).append((h.group(2), h.group(3).strip()))
    out = [f'{len(hits)} matches in {len(by)} files (path: count, first line: text)']
    for p, rows in by.items():
        out.append(f'{p}: {len(rows)}, first {rows[0][0]}: {rows[0][1][:100]}')
    return '\n'.join(out)


# ------------------------------------------------------------ general form

def windows(lines):
    """Pick the lines an agent acts on, with a little context around them."""
    keep = set()
    n = len(lines)
    for i, line in enumerate(lines):
        quiet = QUIET.search(line.strip()) and not SIGNAL.search(line)
        if quiet:
            continue
        if SIGNAL.search(line):
            stack = re.search(r'traceback|panic|exception|error', line, re.I)
            lo, hi = i - 2, i + (8 if stack else 3)
            keep.update(range(max(0, lo), min(n, hi + 1)))
        elif LOCATION.search(line) or SUMMARY.search(line.strip()):
            keep.add(i)
    return keep


def collapse(lines, keep):
    """Render kept lines; replace each gap with a count of its line shapes."""
    out = []
    gap = []

    def flush():
        if not gap:
            return
        if len(gap) <= 3:
            out.extend(l for _, l in gap)
        else:
            shapes = collections.Counter(shape(l) for _, l in gap)
            common = shapes.most_common(3)
            top = ', '.join(f'"{s[:60]}" x{c}' for s, c in common)
            # When a few shapes dominate the gap, the lines that break the
            # pattern are the news: keep them (at most 20).
            odd = []
            if len(gap) > 20 and sum(c for _, c in common) >= 0.85 * len(gap):
                odd = [(i, l) for i, l in gap if shapes[shape(l)] <= 2][:20]
            out.append(f'  [{len(gap)} lines {gap[0][0] + 1}-{gap[-1][0] + 1} omitted: {top}'
                       + (f'; {len(odd)} lines that differ follow' if odd else '') + ']')
            out.extend(f'  {i + 1}: {l}' for i, l in odd)
        gap.clear()

    for i, line in enumerate(lines):
        if i in keep:
            flush()
            out.append(line)
        else:
            gap.append((i, line))
    flush()
    return out


def digest(text, code=0, log_path=None, max_chars=6000):
    lines = text.splitlines()
    head = f'[exit {code}; {len(lines)} lines, {len(text)} chars'
    head += f'; full output: {log_path}]' if log_path else ']'
    if len(text) <= PASS_CHARS:
        return head + '\n' + text

    special = json_digest(text) or grep_digest(lines)
    if special:
        # Safety net: a summary form must never hide an error line.
        extra, seen = [], set()
        for i, l in enumerate(lines):
            if SIGNAL.search(l) and shape(l) not in seen and l.strip() not in special:
                seen.add(shape(l))
                extra.append(f'  {i + 1}: {l[:300]}')
        body = special + (('\nsignal lines:\n' + '\n'.join(extra[:30])) if extra else '')
    else:
        keep = windows(lines)
        keep.update(range(min(5, len(lines))))                  # how it started
        keep.update(range(max(0, len(lines) - 15), len(lines)))  # how it ended
        body = '\n'.join(collapse(lines, keep))
        if len(body) > max_chars:
            # Too many signal lines: keep unique shapes first, in order.
            seen, short = set(), []
            for l in body.splitlines():
                s = shape(l)
                if s not in seen:
                    seen.add(s)
                    short.append(l)
            body = '\n'.join(short)
            if len(body) > max_chars:
                cut = body[:max_chars // 2] + '\n  [... digest cut; read the full output ...]\n' + body[-max_chars // 2:]
                body = cut
    return head + '\n' + body


# ------------------------------------------------------------ CLI

def log_file(cmd):
    root = os.environ.get('CTX_LOG_DIR') or os.path.join(tempfile.gettempdir(), 'ctx-logs')
    os.makedirs(root, exist_ok=True)
    tag = hashlib.sha1(' '.join(cmd).encode()).hexdigest()[:8]
    return os.path.join(root, time.strftime('%Y%m%dT%H%M%S') + f'-{tag}.log')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='mode', required=True)
    r = sub.add_parser('run')
    r.add_argument('--max-chars', type=int, default=6000)
    r.add_argument('cmd', nargs=argparse.REMAINDER)
    f = sub.add_parser('file')
    f.add_argument('path')
    f.add_argument('--exit', type=int, default=0)
    s = sub.add_parser('stdin')
    s.add_argument('--exit', type=int, default=0)
    a = ap.parse_args(argv)
    if a.mode == 'run':
        cmd = a.cmd[1:] if a.cmd[:1] == ['--'] else a.cmd
        if not cmd:
            ap.error('no command')
        path = log_file(cmd)
        with open(path, 'wb') as fh:
            p = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
        text = open(path, errors='replace').read()
        print(digest(text, p.returncode, path, a.max_chars))
        return p.returncode
    if a.mode == 'file':
        text = open(a.path, errors='replace').read()
        print(digest(text, a.exit, a.path))
        return 0
    text = sys.stdin.read()
    path = log_file(['stdin'])
    open(path, 'w').write(text)
    print(digest(text, a.exit, path))
    return 0


if __name__ == '__main__':
    sys.exit(main())
