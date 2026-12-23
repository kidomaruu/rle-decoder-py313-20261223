# Dual-translate split RLE decoder

[![make.fun · u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/kidomaruu/rle-decoder-py313-20261223/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/kidomaruu/rle-decoder-py313-20261223/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)

Entry for the [make.fun](https://make.fun) bounty above. Run: `python3 main.py`.

Decodes one run-length encoded line (lowercase letter + decimal count pairs)
from the single file in `/input` (`MAKEFUN_INPUT_DIR` overrides) to
`/output/<same-id>.out` (`MAKEFUN_OUTPUT_DIR` overrides), followed by one LF.

## Method

Two `bytes.translate` passes turn the line into its two token lists with no
Python-level loop: letters become spaces so `split()` yields the count
tokens, and digits become spaces so `split()` yields the one-letter tokens.
The trailing LF is whitespace to `split()`, so it needs no stripping.
Distinct count tokens are few, so each distinct token is parsed with `int`
once into a dict and the 100k lookups run through
`map(dict.__getitem__, counts)` — faster than `map(int, counts)` and correct
for any count, with no prebuilt table to construct at startup.
`map(operator.mul, letters, counts)` repeats each letter its count of times
in C, and one `b"".join` assembles the answer. Files use raw `os` I/O, and
the final LF is a separate write so the decoded bytes are never copied just
to append it. Only `os` and `operator.mul` are imported; no `re`.

Benchmarked locally (Python 3.12, 9 synthetic 100k-pair lines matching the
hidden distributions, best of 7): this method 144 ms total vs 165 ms for
`map(int)`, 173 ms for a prebuilt 1..999 token dict with fallback, 220 ms
for a prebuilt run-cache dict, 248 ms for a letters-as-bytes zip loop, and
274 ms for a byte-by-byte Python loop.
