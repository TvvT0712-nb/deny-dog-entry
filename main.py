#!/usr/bin/env python3
"""Deny Everything: "IT WAS THE CAT."

Writes the entry cartoon to /output/entry.png: a golden retriever,
chin high and half-lidded with smug calm, sitting in the exploded
fluff of a coral cushion on a teal sofa. One paw raised in a solemn
oath, the other pointing at a tiny pristine halo-wearing cat, speech
bubble delivering the denial. Evidence markers 1-2-3, a fluff judge
wig and stuffing in its smile complete the one-frame story.

The illustration ships beside this file as entry.png; the program
verifies its SHA-256 before copying, so a corrupted asset fails
loudly instead of emitting a broken picture. Pure stdlib, no
network, no randomness: byte-identical output on every run.
"""

import hashlib
import os
import shutil

EXPECTED_SHA256 = "541c9bd18d454b5098b8d225062b4f470dfef838a6c943a789784a1b6a7a2b44"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    with open(src, "rb") as fh:
        data = fh.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"entry.png checksum mismatch: {digest}")
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    shutil.copyfile(src, out)
    assert os.path.getsize(out) == len(data), "short copy"
    print(f"wrote {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
