import argparse
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import ctx_digest  # noqa: E402
import replay  # noqa: E402
import task_ledger  # noqa: E402
import usage_ledger as U  # noqa: E402


class Ledger(unittest.TestCase):
    def events(self):
        return [
            {'kind': 'goal', 'id': 'G', 'text': 'Ship CSV export.'},
            {'kind': 'req', 'id': 'R1', 'text': 'At most 10,000 rows.'},
            {'kind': 'req', 'id': 'R2', 'text': 'UTF-8 with BOM.', 'key': 'BOM'},
            {'kind': 'req', 'id': 'R1', 'text': 'At most 50,000 rows.', 'replaces': 'R1'},
            {'kind': 'open', 'id': 'O1', 'text': 'Slow export.'},
            {'kind': 'close', 'id': 'O1', 'note': 'fixed in 3f2a9c1'},
        ]

    def test_capsule_drops_replaced_values(self):
        c = task_ledger.capsule(self.events())
        self.assertIn('50,000', c)
        self.assertNotIn('10,000', c)
        self.assertIn('R1 (changed)', c)
        self.assertIn('fixed in 3f2a9c1', c)
        self.assertNotIn('## Open problems', c)

    def test_check_finds_missing_requirement(self):
        missing = task_ledger.check(self.events(), 'Goal G. Rows: at most 50,000 rows.')
        self.assertEqual([m['id'] for m in missing], ['R2'])
        self.assertEqual(task_ledger.check(self.events(), 'G R1 R2'), [])

    def test_cli_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'l.jsonl')
            task_ledger.main(['--file', f, 'add', 'req', 'R1', 'Keep the PDF button.'])
            task_ledger.main(['--file', f, 'add', 'req', 'R1', 'Move the PDF button.', '--replaces', 'R1'])
            self.assertEqual(len(task_ledger.load(f)), 2)
            items, _ = task_ledger.state(task_ledger.load(f))
            self.assertEqual([i['text'] for i in items], ['Move the PDF button.'])


class Digest(unittest.TestCase):
    def test_small_output_passes_unchanged(self):
        out = ctx_digest.digest('hello\nworld', 0)
        self.assertTrue(out.endswith('hello\nworld'))

    def test_timestamps_are_not_grep_output(self):
        lines = [f'16:37:{i % 60:02d} INFO worker: batch {i} loaded rows={i * 3}' for i in range(300)]
        lines[150] = "16:37:30 WARNING worker: legacy key 'retries' is ignored"
        out = ctx_digest.digest('\n'.join(lines), 0)
        self.assertIn("legacy key 'retries'", out)

    def test_grep_output_keeps_every_path(self):
        lines = [f'src/m{i % 30}/f.py:{i}: call()' for i in range(400)]
        out = ctx_digest.digest('\n'.join(lines), 0)
        for i in range(30):
            self.assertIn(f'src/m{i}/f.py', out)

    def test_json_rare_value_kept(self):
        items = [{'id': f'j{i}', 'status': 'ok'} for i in range(400)]
        items[123]['status'] = 'failed'
        out = ctx_digest.digest(json.dumps({'items': items}, indent=2), 0)
        self.assertIn('j123', out)

    def test_run_keeps_full_log_and_exit_code(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ['CTX_LOG_DIR'] = d
            code = ctx_digest.main(['run', '--', sys.executable, '-c',
                                    'import sys; print("x\\n" * 3000); sys.exit(3)'])
            self.assertEqual(code, 3)
            self.assertEqual(len(os.listdir(d)), 1)


class Replay(unittest.TestCase):
    def args(self, **kw):
        a = dict(reorient_requests=5, prefix=20000, prefix_scope='workers', pass_chars=4000, digest_ratio=0.2, miss=0.0,
                 reset_at=100000, capsule=2000, rediscover=30000, reorient=3000)
        a.update(kw)
        return argparse.Namespace(**a)

    def session(self, parent=None):
        s = U.Session('claude', 's', parent=parent)
        ctx = 60000
        for i in range(50):
            s.requests.append(U.Request('claude', 's', float(i), 0, 3000 if i else ctx, ctx - (3000 if i else ctx), 500))
            ctx += 3000
        s.results.append((10.5, 40000, 'Bash', None))
        return s

    def test_no_lever_reproduces_baseline(self):
        w = U.PROFILES['opus-5.5']
        base, new = replay.session_cost(self.session(), w, self.args(), set())
        self.assertAlmostEqual(base, new, delta=base * 1e-9)

    def test_levers_never_touch_output_cost(self):
        w = U.PROFILES['opus-5.5']
        s = self.session(parent='p')
        base, new = replay.session_cost(s, w, self.args(), {'prefix', 'digest'})
        floor = sum(r.output for r in s.requests) * w['output']
        self.assertLess(new, base)
        self.assertGreater(new, floor)

    def test_reset_cannot_loop(self):
        # A rediscovery larger than the threshold must not trigger a reset on
        # every later request.
        w = U.PROFILES['opus-5.5']
        s = self.session()
        base, new = replay.session_cost(s, w, self.args(reset_at=30000, rediscover=60000), {'reset'})
        self.assertLess(new, base * 2)  # a reset on every request costs about 5x

    def test_compaction_does_not_make_requests_free(self):
        w = U.PROFILES['opus-5.5']
        s = self.session()
        # A real compaction at request 30 drops the context to 70K.
        s.compaction_times = [29.5]
        for r in s.requests[30:]:
            r.cache_read -= 80000
        base, new = replay.session_cost(s, w, self.args(reset_at=40000, rediscover=0, capsule=0), {'reset'})
        # After a real compaction the requests carry their real context again,
        # so they cost at least what they cost in the baseline.
        after = sum(replay.cost(w, r.input, r.cache_write, r.cache_read, r.output) for r in s.requests[30:])
        pre = U.Session('claude', 's')
        pre.requests = s.requests[:30]
        _, pre_new = replay.session_cost(pre, w, self.args(reset_at=40000, rediscover=0, capsule=0), {'reset'})
        self.assertGreaterEqual(new, pre_new + after)

    def test_prefix_only_for_workers_by_default(self):
        w = U.PROFILES['opus-5.5']
        base, new = replay.session_cost(self.session(parent=None), w, self.args(), {'prefix'})
        self.assertAlmostEqual(base, new, delta=base * 1e-9)


if __name__ == '__main__':
    unittest.main()
