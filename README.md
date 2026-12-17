# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/TvvT0712-nb/deny-dog-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/TvvT0712-nb/deny-dog-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

Entry for the make.fun competition
[u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f).

`main.py` writes one 1024×1024 editorial cartoon to `/output/entry.png`:
a golden retriever sitting proudly, chin high and half-lidded with smug
calm, in the exploded fluff of a coral sofa cushion on a teal sofa. One
paw is raised in a solemn oath, the other points accusingly at a tiny
pristine halo-wearing cat on the armrest, and a speech bubble delivers
the denial: "IT WAS THE CAT." Crime-scene evidence markers 1–2–3, a
fluff judge wig, stuffing caught in the corner of its smile, and fluff
drifts across seat and rug tell the whole story in one frame.

The painterly gouache-style cartoon is embedded in `main.py` as
base85 JPEG data; the program verifies its SHA-256 before writing.
Pure stdlib, no network, no randomness: byte-identical output on every
run, well under the 1 MiB gate.

## Run

```sh
python3 -P -s main.py            # writes /output/entry.png
ENTRY_OUTPUT=/tmp/entry.png python3 -P -s main.py
python3 -m unittest -v           # gate + determinism tests
```
