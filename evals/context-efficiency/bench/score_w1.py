#!/usr/bin/env python3
"""Score views of command output by the facts they keep and the tokens they cost.

Frozen with FROZEN.md. Do not change the scoring after a candidate is measured.
A view is what the agent would read in place of the raw output. A fact counts
as kept when its exact text appears in the view (whitespace collapsed).

  score_w1.py [--cases DIR] [--keys FILE] [--methods raw,head_tail_40,...] [--json OUT]
"""
import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def norm(text):
    return re.sub(r'\s+', ' ', text)


def tokens(text):
    # chars/4 proxy; the same proxy for every method, so ratios are comparable.
    return (len(text) + 3) // 4


def head_tail(text, n):
    lines = text.splitlines()
    if len(lines) <= 2 * n:
        return text
    return '\n'.join(lines[:n] + [f'... {len(lines) - 2 * n} lines omitted ...'] + lines[-n:])


def tail(text, n):
    lines = text.splitlines()
    return '\n'.join(lines[-n:])


def load_digest():
    spec = importlib.util.spec_from_file_location('ctx_digest', os.path.join(ROOT, 'tools', 'ctx_digest.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def methods():
    m = {
        'raw': lambda text, code: text,
        'head_tail_40': lambda text, code: head_tail(text, 40),
        'tail_80': lambda text, code: tail(text, 80),
        'head_tail_10': lambda text, code: head_tail(text, 10),
    }
    if os.path.exists(os.path.join(ROOT, 'tools', 'ctx_digest.py')):
        d = load_digest()
        m['digest'] = lambda text, code: d.digest(text, code, log_path='/logs/run.log')
    return m


def score(cases_dir, keys_path, names):
    keys = json.load(open(keys_path))
    table = methods()
    out = {}
    for name in names:
        fn = table[name]
        rows = []
        for case, k in sorted(keys.items()):
            text = open(os.path.join(cases_dir, case + '.txt'), errors='replace').read()
            code = int(open(os.path.join(cases_dir, case + '.exit')).read().strip() or 0)
            view = fn(text, code)
            nv = norm(view)
            kept = [f for f in k['facts'] if norm(f) in nv]
            rows.append({'case': case, 'facts': len(k['facts']), 'kept': len(kept),
                         'missing': [f for f in k['facts'] if f not in kept],
                         'raw_tokens': tokens(text), 'view_tokens': tokens(view)})
        facts = sum(r['facts'] for r in rows)
        kept = sum(r['kept'] for r in rows)
        raw = sum(r['raw_tokens'] for r in rows)
        view = sum(r['view_tokens'] for r in rows)
        big = [r for r in rows if r['raw_tokens'] > 2000]
        out[name] = {
            'fact_recall': round(kept / facts, 4),
            'cases_complete': sum(r['kept'] == r['facts'] for r in rows),
            'cases': len(rows),
            'min_case_recall': round(min(r['kept'] / r['facts'] for r in rows), 4),
            'view_tokens': view, 'raw_tokens': raw,
            'token_ratio': round(view / raw, 4),
            'token_ratio_large': round(sum(r['view_tokens'] for r in big) / sum(r['raw_tokens'] for r in big), 4) if big else None,
            'rows': rows,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cases', default=os.path.join(ROOT, 'workloads', 'w1_tool_outputs', 'cases'))
    ap.add_argument('--keys', default=os.path.join(ROOT, 'workloads', 'w1_tool_outputs', 'keys.json'))
    ap.add_argument('--methods', default='raw,head_tail_40,tail_80,head_tail_10,digest')
    ap.add_argument('--json')
    a = ap.parse_args()
    names = [n for n in a.methods.split(',') if n in methods()]
    res = score(a.cases, a.keys, names)
    if a.json:
        json.dump(res, open(a.json, 'w'), indent=1)
    print(f"{'method':14} {'recall':>7} {'complete':>9} {'min':>6} {'tokens':>8} {'ratio':>7} {'ratio>2k':>9}")
    for n, r in res.items():
        print(f"{n:14} {r['fact_recall']:7.3f} {r['cases_complete']:>4}/{r['cases']:<4} {r['min_case_recall']:6.2f} "
              f"{r['view_tokens']:8} {r['token_ratio']:7.3f} {r['token_ratio_large'] or 0:9.3f}")
        for row in r['rows']:
            if row['missing']:
                print(f"   miss {row['case']}: {len(row['missing'])} of {row['facts']}")


if __name__ == '__main__':
    main()
