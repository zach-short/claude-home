import unittest

from relay import sim


class RigTests(unittest.TestCase):
    def test_healthy_network_runs_every_job_once(self):
        report = sim.run(seed=5, jobs=12)
        self.assertEqual(report["submitted"], 12)
        self.assertEqual(report["side_effects"], 12)
        self.assertEqual(report["results"], 12)
        self.assertEqual(report["jobs_without_result"], [])

    def test_slow_network_still_delivers(self):
        report = sim.run(seed=9, jobs=6, max_delay=6)
        self.assertEqual(report["jobs_without_result"], [])


if __name__ == "__main__":
    unittest.main()
