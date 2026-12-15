# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/TvvT0712-nb/deny-dog-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/TvvT0712-nb/deny-dog-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

Entry for the make.fun competition
[u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f).

`main.py` draws one 1024×1024 editorial cartoon — a golden retriever
sitting proudly in the exploded fluff of a sofa cushion, paw raised,
side-eyeing the viewer: "THIS CUSHION? NEVER MET IT." — and writes it
to `/output/entry.png`.

The drawing is done by a small pure-stdlib vector rasterizer in the
same file (supersampled 2×, box-downsampled, PNG encoded with `zlib`):
no third-party packages, no network, no randomness, so every run
produces byte-identical output well under the 1 MiB gate.

## Run

```sh
python3 -P -s main.py            # writes /output/entry.png
ENTRY_OUTPUT=/tmp/entry.png python3 -P -s main.py
python3 -m unittest -v           # gate + determinism tests
```
