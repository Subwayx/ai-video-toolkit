import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from toolkit import timecode


class Tests(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(timecode(59.9999), "00:01:00,000")
        self.assertEqual(timecode(3661.125), "01:01:01,125")

    def test_editing(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b, c = [Path(folder)/(n+".mp4") for n in "abc"]
            cmd = [sys.executable, "toolkit.py"]
            subprocess.run(cmd+["motion", "sample.png", "--seconds", "1", "-o", a], check=True)
            subprocess.run(cmd+["trim", a, "--seconds", ".5", "-o", b], check=True)
            subprocess.run(cmd+["join", a, b, "--size", "square", "-o", c], check=True)
            self.assertGreater(c.stat().st_size, 1000)
            result = subprocess.run(cmd+["trim", a, "-o", b], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
