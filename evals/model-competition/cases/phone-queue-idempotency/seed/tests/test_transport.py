import unittest

from relay.contract import MAX_DELAY
from relay.transport import Network


def drain(net, until):
    got = []
    for now in range(until):
        net.advance(now)
        got += [(now, m) for _, m in net.deliver_due(now)]
    return got


class TransportTests(unittest.TestCase):
    def test_same_seed_same_faults(self):
        def run():
            net = Network(seed=11, drop=0.3, duplicate=0.3, max_delay=9)
            for i in range(50):
                net.advance(i)
                net.send("mini", {"n": i})
            return drain(net, 80)
        self.assertEqual(run(), run())

    def test_delay_is_bounded(self):
        net = Network(seed=3, duplicate=0.5, max_delay=MAX_DELAY)
        net.advance(0)
        net.send("phone", {"n": 1})
        got = drain(net, MAX_DELAY + 1)
        self.assertTrue(got)
        self.assertTrue(all(1 <= at <= MAX_DELAY for at, _ in got))

    def test_outage_loses_messages(self):
        net = Network(seed=1)
        net.partition(5, 10)
        for i in range(15):
            net.advance(i)
            net.send("mini", {"n": i})
        numbers = [m["n"] for _, m in drain(net, 20)]
        self.assertEqual(numbers, [0, 1, 2, 3, 4, 10, 11, 12, 13, 14])

    def test_messages_are_copied(self):
        net = Network(seed=1)
        msg = {"payload": {"a": 1}}
        net.send("mini", msg)
        msg["payload"]["a"] = 2
        (_, got), = drain(net, 3)
        self.assertEqual(got["payload"]["a"], 1)


if __name__ == "__main__":
    unittest.main()
