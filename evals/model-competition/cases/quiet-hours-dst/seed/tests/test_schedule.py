import unittest
from datetime import datetime, timezone

from quiet.rules import parse_rule
from quiet.schedule import is_blocked, next_change

UTC = timezone.utc


def rule(days, start, end, name="r"):
    return parse_rule({"name": name, "days": days, "start": start, "end": end})


class ScheduleTests(unittest.TestCase):
    def test_workday(self):
        rules = [rule(["mon", "tue", "wed", "thu", "fri"], "09:00", "17:00")]
        # Wednesday 2026-06-10, New York is UTC-4 in June
        self.assertTrue(is_blocked(rules, datetime(2026, 6, 10, 14, 0, tzinfo=UTC), "America/New_York"))
        self.assertFalse(is_blocked(rules, datetime(2026, 6, 10, 21, 0, tzinfo=UTC), "America/New_York"))
        # Saturday
        self.assertFalse(is_blocked(rules, datetime(2026, 6, 13, 14, 0, tzinfo=UTC), "America/New_York"))

    def test_overnight_every_day(self):
        days = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
        rules = [rule(days, "23:00", "06:00")]
        self.assertTrue(is_blocked(rules, datetime(2026, 6, 10, 3, 0, tzinfo=UTC), "Europe/London"))
        self.assertFalse(is_blocked(rules, datetime(2026, 6, 10, 12, 0, tzinfo=UTC), "Europe/London"))

    def test_next_change(self):
        rules = [rule(["wed"], "09:00", "17:00")]
        start = datetime(2026, 6, 10, 0, 0, tzinfo=UTC)
        self.assertEqual(next_change(rules, start, "UTC"), datetime(2026, 6, 10, 9, 0, tzinfo=UTC))

    def test_naive_rejected(self):
        with self.assertRaises(ValueError):
            is_blocked([], datetime(2026, 6, 10), "UTC")


if __name__ == "__main__":
    unittest.main()
