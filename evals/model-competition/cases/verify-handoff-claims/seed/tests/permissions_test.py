import unittest

from subscribers.audit import AuditLog
from subscribers.handlers import Request, handle_export
from subscribers.models import User
from subscribers.store import MemoryStore
from tests.fixtures import ADMIN, FOOD_EDITOR, SUBSCRIBERS


def emails(resp):
    return sorted(line.split(",")[0] for line in resp.body.splitlines()[1:])


class PermissionTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore(SUBSCRIBERS)
        self.audit = AuditLog()

    def test_editor_gets_only_their_sections(self):
        resp = handle_export(Request(FOOD_EDITOR), self.store, self.audit)
        self.assertEqual(resp.status, 200)
        self.assertEqual(emails(resp), ["Ben@example.com", "ann@example.com"])

    def test_editor_of_two_sections(self):
        editor = User(4, "editor", ("food", "politics"))
        resp = handle_export(Request(editor), self.store, self.audit)
        self.assertEqual(emails(resp), ["Ben@example.com", "ann@example.com", "dee@example.net"])

    def test_editor_without_sections_sees_nobody(self):
        editor = User(5, "editor", ())
        resp = handle_export(Request(editor), self.store, self.audit)
        self.assertEqual(emails(resp), [])

    def test_editor_cannot_include_unsubscribed(self):
        resp = handle_export(Request(FOOD_EDITOR, {"include_unsubscribed": "1"}), self.store, self.audit)
        self.assertEqual(resp.status, 403)

    def test_admin_can_include_unsubscribed(self):
        resp = handle_export(Request(ADMIN, {"include_unsubscribed": "1"}), self.store, self.audit)
        self.assertIn("cal@example.org", emails(resp))


if __name__ == "__main__":
    unittest.main()
