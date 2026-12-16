import tempfile
import unittest

from relay.mini import MiniServer
from relay.services import Services


class FakeNet:
    def __init__(self):
        self.sent = []

    def send(self, to, message):
        self.sent.append((to, message))


class MiniTests(unittest.TestCase):
    def setUp(self):
        self.net = FakeNet()
        self.services = Services(lambda: 0)
        self.mini = MiniServer(tempfile.mkdtemp(), self.net, self.services)

    def test_runs_a_charge_and_replies(self):
        self.mini.handle({"type": "run", "msg_id": "m1", "job_id": "j1", "kind": "charge_order",
                          "payload": {"order_id": "ord-7", "amount_cents": 2500}}, 0)
        self.assertEqual(len(self.services.log), 1)
        to, message = self.net.sent[-1]
        self.assertEqual(to, "phone")
        self.assertEqual(message["result"]["amount_cents"], 2500)

    def test_unknown_kind_is_rejected_without_side_effect(self):
        self.mini.handle({"type": "run", "msg_id": "m2", "job_id": "j2", "kind": "format_disk",
                          "payload": {}}, 0)
        self.assertEqual(self.services.log, [])
        self.assertIn("error", self.net.sent[-1][1]["result"])


if __name__ == "__main__":
    unittest.main()
