import json
import unittest

from subscribers.audit import AuditLog
from subscribers.handlers import Request, handle_export
from subscribers.store import MemoryStore
from tests.fixtures import ADMIN, CONTRIBUTOR, SUBSCRIBERS


class HandlerTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore(SUBSCRIBERS)
        self.audit = AuditLog()

    def test_admin_download(self):
        resp = handle_export(Request(ADMIN), self.store, self.audit)
        self.assertEqual(resp.status, 200)
        self.assertEqual(resp.content_type, "text/csv")
        self.assertIn("attachment", resp.headers["Content-Disposition"])
        self.assertTrue(resp.body.startswith("email,name,section,joined,status\n"))
        self.assertEqual(self.audit.entries[-1]["outcome"], "ok")

    def test_contributor_denied(self):
        resp = handle_export(Request(CONTRIBUTOR), self.store, self.audit)
        self.assertEqual(resp.status, 403)
        self.assertIn("error", json.loads(resp.body))
        self.assertEqual(self.audit.entries, [
            {"user_id": 3, "action": "subscriber_export", "outcome": "denied"}])


if __name__ == "__main__":
    unittest.main()
