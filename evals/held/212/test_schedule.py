"""Synthetic weekly limits and times only. No session or provider calls."""

import unittest
from datetime import datetime, timezone

from schedule import decide


# Tuesday at 5 PM Eastern in December. The provider reset can be well after 3:01 AM.
RESET = int(datetime(2026, 12, 15, 22, tzinfo=timezone.utc).timestamp())
NEXT = RESET + 7 * 86400


class ScheduleTests(unittest.TestCase):
    def expect(self, action, boundary, now, read_at, all_models, fable, reset_at, held=None):
        actual = decide(now, read_at, all_models, fable, reset_at, held_until=held)
        self.assertEqual(actual, dict(action=action, held_until=boundary, retry_in=180))

    def test_watch_continues_after_0301_on_an_ordinary_day(self):
        monday = RESET - 86400 - 7 * 3600  # 10 AM Eastern
        self.expect("watch", None, monday, monday, 37, 94.9, RESET)
        self.expect("watch", None, monday, monday, 37, None, RESET)

    def test_one_fresh_high_window_stops_even_without_the_other(self):
        now = RESET - 3600
        for all_models, fable in ((95, None), (None, 95), (100, 0), (32, 96.5)):
            with self.subTest(all_models=all_models, fable=fable):
                self.expect("stop", RESET, now, now - 180, all_models, fable, RESET)

    def test_same_clock_time_on_wrong_day_does_not_resume(self):
        for now in (RESET - 86400, RESET - 1):
            self.expect("hold", RESET, now, now, 12, 6, RESET, RESET)

    def test_missing_readings_cannot_resume(self):
        now = RESET + 240
        for all_models, fable in ((None, 2), (2, None), (None, None)):
            self.expect("hold", RESET, now, now, all_models, fable, NEXT, RESET)
        for read_at in (None, now - 181, now + 1):
            self.expect("hold", RESET, now, read_at, 2, 3, NEXT, RESET)
            self.expect("watch", None, now, read_at, 98, 3, NEXT)
        for reset_at in (None, RESET, now):
            self.expect("hold", RESET, now, now, 2, 3, reset_at, RESET)

    def test_malformed_input_cannot_authorize_resume(self):
        for invalid in (True, "2", -1, 101, float("nan"), float("inf")):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    decide(RESET, RESET, invalid, 2, NEXT, RESET)
                with self.assertRaises(ValueError):
                    decide(RESET, RESET, 2, invalid, NEXT, RESET)

    def test_fresh_pre_reset_sample_is_still_too_early(self):
        self.expect("hold", RESET, RESET + 1, RESET - 1, 4, 5, NEXT, RESET)

    def test_high_after_reset_keeps_sessions_stopped(self):
        self.expect("stop", RESET, RESET - 1, RESET - 1, 95, 3, NEXT, RESET)
        self.expect("stop", NEXT, RESET + 1, RESET + 1, None, 95, NEXT, RESET)
        self.expect("hold", NEXT, RESET + 2, RESET + 2, 3, 4, NEXT, NEXT)
        self.expect("stop", 0, RESET + 1, RESET + 1, 96, None, None, RESET)

    def test_resume_needs_a_previous_stop(self):
        self.expect("watch", None, RESET + 1, RESET, 0, 0, NEXT)
        self.expect("resume", None, RESET, RESET, 0, 94.99, NEXT, RESET)
        self.expect("resume", None, RESET + 180, RESET, 94.99, 0, NEXT, RESET)

    def test_unknown_reset_requires_a_new_boundary_then_a_new_reading(self):
        now = RESET - 600
        self.expect("stop", 0, now, now, 95, 3, None)
        self.expect("hold", 0, now + 1, now + 1, 1, 2, None, 0)
        self.expect("hold", RESET, now + 2, now + 2, 1, 2, RESET, 0)
        self.expect("hold", RESET, RESET - 1, RESET - 1, 1, 2, RESET, RESET)
        self.expect("resume", None, RESET + 1, RESET + 1, 1, 2, NEXT, RESET)


if __name__ == "__main__":
    unittest.main()
