import json
import unittest

from rollup.events import Malformed, Prompt, Reply, parse_line


def line(obj):
    return json.dumps(obj) + "\n"


REPLY = {
    "type": "assistant",
    "sessionId": "s-1",
    "timestamp": "2026-11-02T09:14:08.411Z",
    "message": {
        "id": "msg_1",
        "model": "claude-opus-5-5",
        "usage": {"input_tokens": 12, "cache_creation_input_tokens": 400,
                  "cache_read_input_tokens": 9000, "output_tokens": 40},
    },
}


class ParseLineTest(unittest.TestCase):
    def test_reply_usage_and_day(self):
        event = parse_line(line(REPLY))
        self.assertIsInstance(event, Reply)
        self.assertEqual(event.day, "2026-11-02")
        self.assertEqual(event.usage, (12, 400, 9000, 40))

    def test_missing_usage_fields_count_as_zero(self):
        obj = json.loads(json.dumps(REPLY))
        obj["message"]["usage"] = {"output_tokens": 7}
        self.assertEqual(parse_line(line(obj)).usage, (0, 0, 0, 7))

    def test_prompt_and_tool_result(self):
        prompt = {"type": "user", "sessionId": "s-1", "uuid": "u-1",
                  "message": {"role": "user", "content": "Fix the gate"}}
        self.assertEqual(parse_line(line(prompt)), Prompt("s-1", "u-1"))
        result = dict(prompt, message={"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t-1", "content": "ok"}]})
        self.assertIsNone(parse_line(line(result)))

    def test_other_types_are_ignored(self):
        self.assertIsNone(parse_line(line({"type": "summary", "summary": "x"})))

    def test_malformed_lines(self):
        bad_stamp = json.loads(json.dumps(REPLY))
        bad_stamp["timestamp"] = "2026-11-02 09:14:08"
        negative = json.loads(json.dumps(REPLY))
        negative["message"]["usage"]["output_tokens"] = -1
        for text in ['{"type": "assistant", "sessionId": ', "[1, 2]", line(bad_stamp), line(negative)]:
            with self.subTest(text=text[:40]):
                with self.assertRaises(Malformed):
                    parse_line(text)


if __name__ == "__main__":
    unittest.main()
