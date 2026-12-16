import unittest

from quiet.rules import parse_rule, parse_time


class ParseTests(unittest.TestCase):
    def test_time(self):
        self.assertEqual(parse_time("00:00"), 0)
        self.assertEqual(parse_time("22:30"), 1350)
        for bad in ("24:00", "7:5", "noon", None, "12:60"):
            with self.assertRaises(ValueError):
                parse_time(bad)

    def test_rule(self):
        r = parse_rule({"name": "Work", "days": ["Mon", "tue"], "start": "09:00", "end": "17:00"})
        self.assertEqual(r.days, frozenset({0, 1}))
        self.assertFalse(r.overnight)
        night = parse_rule({"name": "Night", "days": ["sun"], "start": "22:00", "end": "02:00"})
        self.assertTrue(night.overnight)

    def test_rule_errors(self):
        with self.assertRaises(ValueError):
            parse_rule({"name": "x", "days": [], "start": "01:00", "end": "02:00"})
        with self.assertRaises(ValueError):
            parse_rule({"name": "x", "days": ["funday"], "start": "01:00", "end": "02:00"})
        with self.assertRaises(ValueError):
            parse_rule({"name": "x", "days": ["mon"], "start": "01:00", "end": "01:00"})


if __name__ == "__main__":
    unittest.main()
