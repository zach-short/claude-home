"""Run with python3 -B test_scan.py."""

import subprocess
import sys
import unittest
from pathlib import Path

from scan import candidate, findings


def run_cli(*args, data=b""):
    script = Path(__file__).with_name("scan.py")
    return subprocess.run([sys.executable, "-B", str(script), *args],
                          input=data, capture_output=True)


class ScanTests(unittest.TestCase):
    def test_offsets_and_privacy(self):
        text = "Private\t\U0001f332\u200b\r\n\x01\r\u00ad\nA\u00a0"
        result = run_cli("-", data=text.encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode().splitlines(), [
            "1:10 U+200B formatting, script or direction (ZERO WIDTH SPACE)",
            "2:1 U+0001 unexpected control",
            "3:1 U+00AD soft hyphen (optional line break)",
            "4:2 U+00A0 spacing or layout (NO-BREAK SPACE)",
        ])

    def test_script_and_layout(self):
        text = "\ufeff\u200c\u200d\u202e\u2060\u202f\u2009\u034f\ufe0f\U000e0100\u2028\x7f"
        reports = list(findings(text))
        self.assertEqual(len(reports), len(text))
        for char, report in zip(text, reports):
            self.assertIn(f"U+{ord(char):04X} ", report)
        self.assertTrue(reports[-1].startswith("2:1 "))

    def test_ordinary_text(self):
        self.assertEqual(list(findings("Zo\u00eb\tJose\u0301\r\n\u6771\u4eac")), [])

    def test_file_input(self):
        before = Path(__file__).read_bytes()
        result = run_cli(__file__)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(Path(__file__).read_bytes(), before)

    def test_read_errors_are_private(self):
        for result in (run_cli("-", data=b"Private\xff"), run_cli("Private/missing")):
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"Private", result.stderr)

    def test_candidate_preserves_spacing_and_internal_breaks(self):
        text = "\u200bThe\u200b  \u200bfirst word.\u200b\r\nA\u200bB\u200b"
        result = run_cli("--clean-plain", "-", data=text.encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "The  first word.\r\nA\u200bB".encode())
        self.assertEqual(result.stderr, b"")

    def test_repeated_marks(self):
        marks = "\u200b" * 4
        expected = "A" + marks + "B C"
        result = candidate(marks + "A" + marks + "B" + marks + " C" + marks)
        self.assertEqual(result, expected)
        self.assertEqual(candidate(result), expected)

    def test_refuse_complete_selection(self):
        for sample in ('"Quote"', "x = y", "    code", "> quote", "a.example",
                       "https://example.org", "a.\u200borg", "Zo\u00eb", "\u00a0",
                       "\u2067", "\u200d", "\u200c", "\U0001f332", "\x00", "\t"):
            with self.subTest(sample=ascii(sample)), self.assertRaises(ValueError):
                candidate("One \u200bword.\n" + sample)

    def test_no_output_for_refused_cleanup(self):
        for result in (run_cli("--clean-plain", __file__),
                       run_cli("--clean-plain", "-", data=b"Private <code>")):
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"Private", result.stderr)


if __name__ == "__main__":
    unittest.main()
