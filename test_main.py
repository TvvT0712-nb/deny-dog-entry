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
    env = dict(os.environ)
    env["ENTRY_OUTPUT"] = str(out_path)
    subprocess.run(
        [sys.executable, "-P", "-s", str(ROOT / "main.py")],
        check=True, env=env, cwd=ROOT, timeout=120,
    )
    return Path(out_path).read_bytes()


def jpeg_size(data):
    """Walk JPEG markers to the start-of-frame and read its dimensions."""
    assert data[:2] == b"\xff\xd8", "missing JPEG SOI"
    pos = 2
    while pos < len(data) - 1:
        assert data[pos] == 0xFF, f"expected marker at {pos}"
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/1/2
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no SOF found
            break
        (length,) = struct.unpack(">H", data[pos + 2:pos + 4])
        pos += 2 + length
    raise AssertionError("no JPEG start-of-frame marker")


class EntryGateTest(unittest.TestCase):
    def test_jpeg_gate_and_determinism(self):
        with tempfile.TemporaryDirectory() as td:
            a = run_entry(Path(td) / "a.png")
            b = run_entry(Path(td) / "b.png")
        self.assertLessEqual(len(a), 1_048_576)
        self.assertTrue(a.endswith(b"\xff\xd9"), "missing JPEG EOI")
        self.assertEqual(jpeg_size(a), (1024, 1024))
        self.assertEqual(hashlib.sha256(a).hexdigest(),
                         hashlib.sha256(b).hexdigest())


if __name__ == "__main__":
    unittest.main()
