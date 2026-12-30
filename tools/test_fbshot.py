"""Run with python3 tools/test_fbshot.py. All log records are synthetic."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


FIRST = "fbshot 1: begin 1 1\nfbshot 1: AQID\nfbshot 1: end\n"
SECOND = "fbshot 2: begin 2 1\nfbshot 2: BAUG\nfbshot 2: BwgJ\nfbshot 2: end\n"
SHORT = SECOND.replace("fbshot 2: BwgJ\n", "")


class FbshotTest(unittest.TestCase):
    def extract(self, log, *args):
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp, "run.log"), Path(tmp, "out.png")
            source.write_text(log)
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("fbshot.py")), str(source), str(out), *args],
                capture_output=True, text=True)
            return result, out.read_bytes() if out.exists() else None

    def test_latest_complete_and_explicit_choice(self):
        first = self.extract(FIRST)[1]
        second = self.extract(SECOND)[1]
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertNotEqual(first, second)
        self.assertEqual(self.extract(FIRST + SECOND)[1], second)
        self.assertEqual(self.extract(FIRST + SECOND, "1")[1], first)

    def test_incomplete_tail_does_not_hide_earlier_capture(self):
        first = self.extract(FIRST)[1]
        for tail in (SHORT, SECOND.replace("BwgJ", "X"), SECOND.replace("begin 2 1", "begin"),
                     SECOND.replace("begin 2 1", "begin 0 1"), SECOND.replace("fbshot 2: end", "")):
            with self.subTest(tail=tail):
                result, data = self.extract(FIRST + tail)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(data, first)

    def test_no_silent_substitution_when_number_is_explicit(self):
        result, data = self.extract(FIRST + SHORT, "2")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("picture 2", result.stderr)
        self.assertIsNone(data)

    def test_bad_chunk_cannot_become_black_pixels(self):
        result, data = self.extract(FIRST.replace("AQID", "AQI!"))
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIsNone(data)


if __name__ == "__main__":
    unittest.main()
