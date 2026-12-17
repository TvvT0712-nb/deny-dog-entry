import hashlib
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_entry(out_path):
    env = dict(os.environ, ENTRY_OUTPUT=str(out_path))
    subprocess.run([sys.executable, "-P", "-s", str(ROOT / "main.py")],
                   check=True, env=env, cwd=ROOT, timeout=120)
    return Path(out_path).read_bytes()


class EntryGateTest(unittest.TestCase):
    def test_png_gate_and_determinism(self):
        with tempfile.TemporaryDirectory() as td:
            a = run_entry(Path(td) / "a.png")
            b = run_entry(Path(td) / "b.png")
        self.assertLessEqual(len(a), 1_048_576)
        self.assertEqual(a[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", a[16:24])
        self.assertEqual((width, height), (1024, 1024))
        self.assertEqual(hashlib.sha256(a).hexdigest(),
                         hashlib.sha256(b).hexdigest())


if __name__ == "__main__":
    unittest.main()
