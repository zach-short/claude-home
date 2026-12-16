import unittest
from datetime import date
from unittest import mock

from subscribers.export import COLUMNS, export_subscribers, to_csv
from subscribers.models import Subscriber
from subscribers.store import MemoryStore
from tests.fixtures import ADMIN, SUBSCRIBERS


class ExportTests(unittest.TestCase):
    def test_header_and_column_order(self):
        text, count = export_subscribers(ADMIN, MemoryStore(SUBSCRIBERS[:1]))
        lines = text.splitlines()
        self.assertEqual(lines[0], ",".join(COLUMNS))
        self.assertEqual(lines[1], "maria@example.com,Maria Lopez,outdoors,2025-03-14,active")
        self.assertEqual(count, 1)

    def test_sorted_by_email_ignoring_case(self):
        store = MemoryStore([s for s in SUBSCRIBERS if s.status == "active"])
        text, _ = export_subscribers(ADMIN, store)
        emails = [line.split(",")[0] for line in text.splitlines()[1:]]
        self.assertEqual(emails, ["ann@example.com", "Ben@example.com", "dee@example.net", "maria@example.com"])

    def test_unsubscribed_left_out(self):
        store = MemoryStore(SUBSCRIBERS)
        active = [s for s in SUBSCRIBERS if s.status == "active"]
        with mock.patch.object(store, "subscribers", return_value=active) as fake:
            text, count = export_subscribers(ADMIN, store)
        fake.assert_called_once_with(include_unsubscribed=False)
        self.assertNotIn("cal@example.org", text)
        self.assertEqual(count, 4)

    def test_commas_and_quotes_are_quoted(self):
        s = Subscriber("q@example.com", 'Quinn "Q", Jr.', "food", date(2025, 1, 1), "active")
        self.assertIn('"Quinn ""Q"", Jr."', to_csv([s]))


if __name__ == "__main__":
    unittest.main()
