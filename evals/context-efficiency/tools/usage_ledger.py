#!/usr/bin/env python3
"""Decompose agent token use into what was new and what was re-read.

Provider neutral. Each adapter turns a local log into a stream of Request
records (one model call each) and ToolOutput records (bytes a tool returned
into context). Only numbers, tool names and timestamps are read. No message
text leaves the parser, and the report holds aggregates only.

Adapters:
  claude   Claude Code transcripts (~/.claude/projects/**/*.jsonl)
  codex    Codex rollouts (~/.codex/sessions/**/rollout-*.jsonl)
  generic  JSONL with {"session","t","input","cache_write","cache_read","output"}

Usage:
  usage_ledger.py report [--since YYYY-MM-DD] [--claude DIR] [--codex DIR]
                         [--generic FILE] [--json OUT]
"""
import argparse
import bisect
import hashlib
import collections
import glob
import json
import math
import os
import statistics
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone

# Price ratios relative to one uncached input token. Sources: Anthropic API
# prices cached 2026-11-03 in the claude-api skill (Opus 5.5 $4 in, $20 out,
# $0.20 cache read; writes 1.25x for 5 minutes, 2x for 1 hour). Codex values are
# an assumption (cached input 0.1x, output 8x) until a current price is checked.
# Subscription allowances do not publish their weights, so every weighted
# figure here is an API-price proxy, not a measured allowance cost.
SALT = os.urandom(16).hex()  # per run, so digests never match across runs

PROFILES = {
    'opus-5.5': dict(input=1.0, cache_write=1.25, cache_read=0.05, output=5.0),
    'sonnet-5.5': dict(input=1.0, cache_write=1.25, cache_read=0.05, output=5.0),
    'older-claude': dict(input=1.0, cache_write=1.25, cache_read=0.10, output=5.0),
    'codex-assumed': dict(input=1.0, cache_write=1.0, cache_read=0.10, output=8.0),
    'raw-count': dict(input=1.0, cache_write=1.0, cache_read=1.0, output=1.0),
}


@dataclass
class Request:
    engine: str
    session: str
    t: float
    input: int = 0          # uncached input tokens
    cache_write: int = 0    # tokens written to cache this call
    cache_read: int = 0     # tokens read from cache this call
    output: int = 0

    @property
    def context(self):
        return self.input + self.cache_write + self.cache_read

    @property
    def observed(self):
        return self.context + self.output


@dataclass
class Session:
    engine: str
    key: str
    requests: list = field(default_factory=list)
    tool_bytes: collections.Counter = field(default_factory=collections.Counter)
    tool_calls: collections.Counter = field(default_factory=collections.Counter)
    tool_sizes: list = field(default_factory=list)
    results: list = field(default_factory=list)   # (t, chars, tool, file_digest or None)
    compaction_times: list = field(default_factory=list)
    compactions: int = 0
    parent: str = None


def stamp(value):
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()
    except Exception:
        return None


def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0 else 0


def text_len(content):
    """Length in characters of a tool result, without keeping the text."""
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        total = 0
        for part in content:
            if isinstance(part, dict):
                if part.get('type') in ('text', 'input_text', 'output_text'):
                    total += len(part.get('text') or '')
                elif part.get('type') in ('image', 'input_image'):
                    total += 6000  # rough token-equivalent bytes for one image
            elif isinstance(part, str):
                total += len(part)
        return total
    return 0


# ---------------------------------------------------------------- adapters

def claude_sessions(root, since):
    for path in glob.glob(os.path.join(root, '*', '*.jsonl')) + \
            glob.glob(os.path.join(root, '*', '*', 'subagents', '*.jsonl')):
        try:
            if os.path.getmtime(path) < since:
                continue
        except OSError:
            continue
        parent = None
        if os.sep + 'subagents' + os.sep in path:
            parent = os.path.basename(os.path.dirname(os.path.dirname(path)))
        s = Session('claude', os.path.splitext(os.path.basename(path))[0], parent=parent)
        seen = {}
        names = {}
        files = {}
        try:
            fh = open(path, errors='replace')
        except OSError:
            continue
        with fh:
            for line in fh:
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                kind = o.get('type')
                if kind == 'system' and o.get('subtype') == 'compact_boundary':
                    s.compactions += 1
                    s.compaction_times.append(stamp(o.get('timestamp') or '') or 0)
                    continue
                m = o.get('message')
                if not isinstance(m, dict):
                    continue
                t = stamp(o.get('timestamp') or '') or 0
                if kind == 'assistant':
                    for part in m.get('content') or []:
                        if isinstance(part, dict) and part.get('type') == 'tool_use':
                            names[part.get('id')] = part.get('name') or '?'
                            inp = part.get('input') if isinstance(part.get('input'), dict) else {}
                            fp = inp.get('file_path') if part.get('name') == 'Read' else None
                            if fp:
                                # Keep only a salted digest so repeated reads can be
                                # counted without storing a path.
                                files[part.get('id')] = hashlib.sha256(
                                    (SALT + fp + str(inp.get('offset')) + str(inp.get('limit'))).encode()).hexdigest()[:16]
                    u = m.get('usage')
                    rid = o.get('requestId') or m.get('id')
                    if isinstance(u, dict) and rid and t >= since:
                        # Streaming writes one line per content block with the
                        # same usage; keep the largest output seen per request.
                        r = Request('claude', s.key, t, num(u.get('input_tokens')),
                                    num(u.get('cache_creation_input_tokens')),
                                    num(u.get('cache_read_input_tokens')),
                                    num(u.get('output_tokens')))
                        old = seen.get(rid)
                        if old is None or r.output >= old.output:
                            seen[rid] = r
                elif kind == 'user' and t >= since:
                    for part in m.get('content') or [] if isinstance(m.get('content'), list) else []:
                        if isinstance(part, dict) and part.get('type') == 'tool_result':
                            n = text_len(part.get('content'))
                            name = names.get(part.get('tool_use_id'), '?')
                            s.tool_bytes[name] += n
                            s.tool_calls[name] += 1
                            s.tool_sizes.append(n)
                            s.results.append((t, n, name, files.get(part.get('tool_use_id'))))
        s.requests = sorted(seen.values(), key=lambda r: r.t)
        if s.requests:
            yield s


def codex_sessions(root, since):
    for path in glob.glob(os.path.join(root, '**', 'rollout-*.jsonl'), recursive=True):
        try:
            if os.path.getmtime(path) < since:
                continue
        except OSError:
            continue
        s = Session('codex', os.path.splitext(os.path.basename(path))[0])
        names = {}
        seen = {}
        try:
            fh = open(path, errors='replace')
        except OSError:
            continue
        with fh:
            for line in fh:
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                kind, p = o.get('type'), o.get('payload') or {}
                if not isinstance(p, dict):
                    continue
                t = stamp(o.get('timestamp') or '') or 0
                if t < since:
                    continue
                if kind == 'token_usage_record':
                    u = p.get('usage') or {}
                    total_in = num(u.get('input_tokens'))
                    cached = num(u.get('cached_input_tokens'))
                    write = num(u.get('cache_write_input_tokens'))
                    rid = p.get('response_id') or (t, total_in)
                    # Codex input_tokens already includes cached tokens.
                    seen[rid] = Request('codex', s.key, t, max(total_in - cached - write, 0),
                                        write, cached, num(u.get('output_tokens')))
                elif kind == 'response_item':
                    pt = p.get('type')
                    if pt in ('function_call', 'custom_tool_call', 'local_shell_call'):
                        names[p.get('call_id')] = p.get('name') or pt
                    elif pt in ('function_call_output', 'custom_tool_call_output'):
                        out = p.get('output')
                        if isinstance(out, dict):
                            out = out.get('content') or out.get('output') or ''
                        n = text_len(out)
                        name = names.get(p.get('call_id'), '?')
                        s.tool_bytes[name] += n
                        s.tool_calls[name] += 1
                        s.tool_sizes.append(n)
                        s.results.append((t, n, name, None))
                elif kind == 'compacted' or (kind == 'event_msg' and p.get('type') in ('context_compacted', 'compacted')):
                    s.compactions += 1
                    s.compaction_times.append(t)
        s.requests = sorted(seen.values(), key=lambda r: r.t)
        if s.requests:
            yield s


def generic_sessions(path):
    by = collections.defaultdict(lambda: None)
    with open(path) as fh:
        for line in fh:
            o = json.loads(line)
            key = str(o.get('session', 'one'))
            if by[key] is None:
                by[key] = Session(o.get('engine', 'generic'), key)
            by[key].requests.append(Request(by[key].engine, key, o.get('t', 0), num(o.get('input')),
                                            num(o.get('cache_write')), num(o.get('cache_read')),
                                            num(o.get('output'))))
    return [s for s in by.values() if s]


# ---------------------------------------------------------------- analysis

def pct(values, q):
    if not values:
        return 0
    values = sorted(values)
    return values[min(len(values) - 1, int(q * len(values)))]


def summarize(sessions, profile):
    w = PROFILES[profile]
    reqs = [r for s in sessions for r in s.requests]
    tot = dict(input=sum(r.input for r in reqs), cache_write=sum(r.cache_write for r in reqs),
               cache_read=sum(r.cache_read for r in reqs), output=sum(r.output for r in reqs))
    observed = sum(tot.values())
    new = tot['input'] + tot['cache_write'] + tot['output']
    weighted = sum(tot[k] * w[k] for k in tot)
    weighted_parts = {k: round(tot[k] * w[k] / weighted, 4) if weighted else 0 for k in tot}
    contexts = [r.context for r in reqs]

    # Where does re-reading come from? For each session, the cost of request i
    # is its context. Split total context into the part that would remain if
    # every request saw only the median early context (the "floor" of a fresh
    # worker) and the growth above that.
    growth = 0
    early_total = 0
    halves = []
    for s in sessions:
        cs = [r.context for r in s.requests]
        if len(cs) < 4:
            continue
        base = statistics.median(cs[:3])
        early_total += base * len(cs)
        growth += sum(max(c - base, 0) for c in cs)
        h = len(cs) // 2
        halves.append((sum(cs[:h]) / h, sum(cs[h:]) / (len(cs) - h)))

    # Cache rebuilds: a write larger than the growth since the last request
    # means a prefix that was already paid for was written again (expired
    # cache, changed prefix, model or effort switch, compaction).
    rebuild = 0
    first_contexts = []
    fixed = 0
    for s in sessions:
        prev = None
        if s.requests:
            first = s.requests[0].context
            first_contexts.append(first)
            fixed += sum(min(r.context, first) for r in s.requests)
        for r in s.requests:
            if prev is not None:
                rebuild += max(0, r.cache_write + r.input - max(0, r.context - prev))
            prev = r.context

    # Exposure: a tool output stays in context and is re-read by every later
    # request until the next compaction. Sum chars/4 x later requests.
    exposure = collections.Counter()
    big_exposure = 0
    reread_file_tokens = 0
    rediscovered_file_tokens = 0
    read_file_tokens = 0
    family_seen = collections.defaultdict(set)
    for s in sorted(sessions, key=lambda s: s.requests[0].t if s.requests else 0):
        times = [r.t for r in s.requests]
        comp = sorted(s.compaction_times)
        own = set()
        fam = family_seen[s.parent or s.key]
        for t, n, name, digest in s.results:
            i = bisect.bisect_right(times, t)
            j = bisect.bisect_right(comp, t)
            end = bisect.bisect_right(times, comp[j]) if j < len(comp) else len(times)
            later = max(0, end - i)
            exposure[name] += n / 4 * later
            if n > 8000:
                big_exposure += n / 4 * later
            if digest:
                read_file_tokens += n / 4
                if digest in own:
                    reread_file_tokens += n / 4
                elif digest in fam:
                    rediscovered_file_tokens += n / 4
                own.add(digest)
        fam.update(own)
    total_reads = tot['cache_read'] + tot['input'] + tot['cache_write']
    # The model's own output (text, tool inputs such as Edit bodies, thinking
    # where the harness keeps it) is also re-read by later requests.
    out_exposure = 0
    for s in sessions:
        comp = sorted(s.compaction_times)
        times = [r.t for r in s.requests]
        for i, r in enumerate(s.requests):
            j = bisect.bisect_right(comp, r.t)
            end = bisect.bisect_right(times, comp[j]) if j < len(comp) else len(times)
            out_exposure += r.output * max(0, end - i - 1)

    tool_bytes = collections.Counter()
    tool_calls = collections.Counter()
    sizes = []
    for s in sessions:
        tool_bytes.update(s.tool_bytes)
        tool_calls.update(s.tool_calls)
        sizes.extend(s.tool_sizes)
    tool_tokens = sum(tool_bytes.values()) / 4

    per_session = sorted((sum(r.observed for r in s.requests) for s in sessions), reverse=True)
    top = per_session[:max(1, len(per_session) // 20)]

    return {
        'profile': profile,
        'sessions': len(sessions),
        'subagent_sessions': sum(1 for s in sessions if s.parent),
        'requests': len(reqs),
        'compactions': sum(s.compactions for s in sessions),
        'observed_tokens': observed,
        'parts': tot,
        'share_of_observed': {k: round(v / observed, 4) if observed else 0 for k, v in tot.items()},
        'new_tokens': new,
        'reread_multiplier': round(observed / new, 1) if new else None,
        'weighted_units': round(weighted),
        'weighted_share': weighted_parts,
        'weighted_vs_raw': round(weighted / observed, 4) if observed else None,
        'context_per_request': {'p50': pct(contexts, .5), 'p90': pct(contexts, .9),
                                'max': max(contexts) if contexts else 0,
                                'mean': round(statistics.mean(contexts)) if contexts else 0},
        'requests_per_session': {'p50': pct([len(s.requests) for s in sessions], .5),
                                 'p90': pct([len(s.requests) for s in sessions], .9),
                                 'max': max((len(s.requests) for s in sessions), default=0)},
        'cache_rebuild_tokens': rebuild,
        'cache_rebuild_share_of_writes': round(rebuild / (tot['cache_write'] + tot['input']), 4)
            if tot['cache_write'] + tot['input'] else None,
        'first_request_context': {'p10': pct(first_contexts, .1), 'p50': pct(first_contexts, .5),
                                  'p90': pct(first_contexts, .9)},
        'fixed_prefix_share_of_context': round(fixed / sum(contexts), 4) if contexts else None,
        'context_growth_share': round(growth / (growth + early_total), 4) if growth + early_total else None,
        'late_vs_early_context': round(statistics.mean(b / a for a, b in halves if a), 2) if halves else None,
        'top5pct_sessions_share': round(sum(top) / sum(per_session), 4) if per_session else None,
        'tool_output_tokens_est': round(tool_tokens),
        'tool_output_share_of_new': round(tool_tokens / new, 4) if new else None,
        'tool_output_size_chars': {'p50': pct(sizes, .5), 'p90': pct(sizes, .9),
                                   'p99': pct(sizes, .99), 'max': max(sizes) if sizes else 0},
        'model_output_share_of_context_reads': round(out_exposure / total_reads, 4) if total_reads else None,
        'tool_output_share_of_context_reads': round(sum(exposure.values()) / total_reads, 4) if total_reads else None,
        'large_output_share_of_context_reads': round(big_exposure / total_reads, 4) if total_reads else None,
        'read_tool_tokens': round(read_file_tokens),
        'same_session_reread_share_of_read': round(reread_file_tokens / read_file_tokens, 4) if read_file_tokens else None,
        'cross_worker_reread_share_of_read': round(rediscovered_file_tokens / read_file_tokens, 4) if read_file_tokens else None,
        'tool_output_by_tool': [
            {'tool': (n if not n.startswith('mcp__') else 'mcp:' + n.split('__')[1][:20]),
             'calls': tool_calls[n], 'tokens_est': round(b / 4),
             'context_read_share': round(exposure[n] / total_reads, 4) if total_reads else None,
             'share': round(b / sum(tool_bytes.values()), 4)}
            for n, b in tool_bytes.most_common(12)],
    }


def lifetime_cost(session, weights):
    """Weighted cost of one session, used by the replay model."""
    return sum(r.input * weights['input'] + r.cache_write * weights['cache_write'] +
               r.cache_read * weights['cache_read'] + r.output * weights['output']
               for r in session.requests)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['report'])
    ap.add_argument('--since', default='1970-01-01')
    ap.add_argument('--claude', default=os.path.expanduser('~/.claude/projects'))
    ap.add_argument('--codex', default=os.path.expanduser('~/.codex/sessions'))
    ap.add_argument('--generic')
    ap.add_argument('--no-claude', action='store_true')
    ap.add_argument('--no-codex', action='store_true')
    ap.add_argument('--json')
    a = ap.parse_args(argv)
    since = datetime.fromisoformat(a.since).replace(tzinfo=timezone.utc).timestamp()
    out = {'since': a.since}
    if a.generic:
        out['generic'] = summarize(generic_sessions(a.generic), 'raw-count')
    if not a.no_claude and os.path.isdir(a.claude):
        cs = list(claude_sessions(a.claude, since))
        out['claude'] = summarize(cs, 'opus-5.5')
        out['claude_raw'] = {'weighted_vs_raw_older_prices': summarize(cs, 'older-claude')['weighted_vs_raw']}
    if not a.no_codex and os.path.isdir(a.codex):
        xs = list(codex_sessions(a.codex, since))
        out['codex'] = summarize(xs, 'codex-assumed')
    text = json.dumps(out, indent=2)
    if a.json:
        with open(a.json, 'w') as fh:
            fh.write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
