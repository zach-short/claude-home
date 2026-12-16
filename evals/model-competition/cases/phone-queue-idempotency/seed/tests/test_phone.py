import tempfile
import unittest

from relay.phone import PhoneQueue


class FakeNet:
    def __init__(self):
        self.sent = []

    def send(self, to, message):
        self.sent.append((to, message))


class PhoneTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.net = FakeNet()

    def test_submitted_jobs_survive_a_restart(self):
        phone = PhoneQueue(self.dir, self.net)
        a = phone.submit("send_email", {"to": "a@example.com", "subject": "hi"})
        b = phone.submit("run_agent", {"task": "lint"})
        again = PhoneQueue(self.dir, self.net)
        self.assertEqual(again.pending(), [a, b])

    def test_tick_sends_queued_jobs_to_the_mini(self):
        phone = PhoneQueue(self.dir, self.net)
        phone.submit("run_agent", {"task": "lint"})
        phone.tick(0)
        self.assertEqual(len(self.net.sent), 1)
        to, message = self.net.sent[0]
        self.assertEqual(to, "mini")
        self.assertEqual(message["kind"], "run_agent")
        self.assertEqual(message["payload"], {"task": "lint"})

    def test_take_results_returns_each_result_once(self):
        phone = PhoneQueue(self.dir, self.net)
        phone.submit("run_agent", {"task": "lint"})
        phone.tick(0)
        reply = {"type": "result", "result": {"run_id": "run-00001", "status": "finished"}}
        reply.update({k: v for k, v in self.net.sent[0][1].items() if k not in ("type", "kind", "payload")})
        phone.handle(reply, 1)
        first = phone.take_results()
        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["result"]["run_id"], "run-00001")
        self.assertEqual(first[0]["kind"], "run_agent")
        self.assertEqual(phone.take_results(), [])
        self.assertEqual(phone.pending(), [])


if __name__ == "__main__":
    unittest.main()
