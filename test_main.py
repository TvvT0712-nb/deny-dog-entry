import hashlib
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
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


class EntryGateTest(unittest.TestCase):
    def test_png_gate_and_determinism(self):
        with tempfile.TemporaryDirectory() as td:
            a = run_entry(Path(td) / "a.png")
            b = run_entry(Path(td) / "b.png")
        self.assertEqual(a[:8], b"\x89PNG\r\n\x1a\n")
        self.assertLessEqual(len(a), 1_048_576)
        # IHDR is first chunk: length(4) type(4) width(4) height(4)
        self.assertEqual(a[12:16], b"IHDR")
        width, height = struct.unpack(">II", a[16:24])
        self.assertEqual((width, height), (1024, 1024))
        # Walk chunks: CRCs valid, ends with IEND, IDAT inflates to full raster.
        pos = 8
        idat = b""
        seen_iend = False
        while pos < len(a):
            (length,) = struct.unpack(">I", a[pos:pos + 4])
            kind = a[pos + 4:pos + 8]
            body = a[pos + 8:pos + 8 + length]
            (crc,) = struct.unpack(">I", a[pos + 8 + length:pos + 12 + length])
            self.assertEqual(crc, zlib.crc32(kind + body) & 0xFFFFFFFF)
            if kind == b"IDAT":
                idat += body
            if kind == b"IEND":
                seen_iend = True
            pos += 12 + length
        self.assertTrue(seen_iend)
        self.assertEqual(pos, len(a))
        raw = zlib.decompress(idat)
        self.assertEqual(len(raw), 1024 * (1 + 1024 * 3))
        self.assertEqual(hashlib.sha256(a).hexdigest(),
                         hashlib.sha256(b).hexdigest())


if __name__ == "__main__":
    unittest.main()
