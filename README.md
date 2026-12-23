# One dict lookup per run: uint16 token keys, sparse-multi resync, raw FD I/O

Run-length decoder for `python3 -P -s main.py`: reads the single file in
`/input`, writes the decoded bytes plus a trailing LF to `/output`.
Standard library only (`os`, `operator`).

## Method

- **Single-digit fast path.** A pair with a one-digit count is exactly two
  bytes, so casting a `memoryview` of the input to `uint16` turns every
  pair into an integer token key (`letter | digit << 8`). One
  `map(dict.__getitem__, ...)` plus `b''.join` decodes the whole input:
  no `split`, no per-token objects. The dict fills lazily (at most 234
  entries) and its `__missing__` validates keys, so a chunk containing a
  multi-digit count raises `KeyError` instead of decoding garbage.
  Input is processed in 16 KiB chunks whose ends are forced back onto
  pair boundaries, so a failed chunk never poisons the decoded prefix.
- **Sparse-multi resync.** When a chunk fails, a sample of the remainder
  is translated (letters to `a`, digits to `1`) and digit-digit adjacency
  (`11`) estimates multi-digit density. If multi-digit counts are rare,
  each one is located with `bytes.find`, the pure single-digit segments
  between them still decode through the uint16 dict, and the multi-digit
  pairs are expanded individually. A density guard bails out to the
  general decoder if the sample misjudged.
- **General path.** Dual `bytes.translate` + `split` separates letters
  and counts; tokens are rebuilt with `map(add, ...)` and decoded through
  a lazily-filled token cache, or expanded directly with `map(mul, ...)`
  when tokens are few or counts are mostly multi-digit (measured
  crossover at ~1.85 digits per pair).
- **I/O.** Raw `os.listdir`/`os.open`/`os.read` (single read),
  `os.writev` for output plus LF without a copy, then `os._exit(0)` to
  skip interpreter shutdown.

Alternatives benchmarked and rejected: preseeded token dicts (build cost
beats the saved cache misses; literal dicts cost ~1 ms of compile time),
`str.translate` token split (~1.7x slower than dual `bytes.translate`),
one-call `struct.pack` (slowest; format construction dominates), and
`array('H')` / `struct.unpack` token keys (import cost eats the gain over
`memoryview.cast`).

## Local benchmark

Decode-only medians on the build VM (throttled shared CPU, Python 3.12;
relative numbers are what matter), candidate vs a dual-translate
per-input token-cache baseline:

| distribution | baseline | this entry |
| --- | ---: | ---: |
| 100k pairs, counts 1-9 | 19.9 ms | 10.0 ms |
| public p2-large (99.7% single-digit) | 19.7 ms | 11.9 ms |
| 90k pairs, multi-digit 1 in 500 | 17.6 ms | 10.3 ms |
| 20k pairs, counts 1-99 | 6.2 ms | 5.3 ms |
| 18k pairs, counts 10-99 | 5.4 ms | 4.7 ms |
| 100 pairs, counts ~10000 | 0.15 ms | 0.10 ms |
| 200 pairs, counts 1-9 | 0.095 ms | 0.041 ms |
| public p1-practice (frequent multi-digit) | 15.9 ms | 16.1 ms |
| 50k pairs, counts 1-12 | 11.6 ms | 11.7 ms |

Full-process CPU (including interpreter startup, `python3 -P -s`):
p2-large 66.3 ms baseline vs 49.8 ms this entry; 100k single-digit pairs
65.9 ms vs 45.4 ms; small/frequent-multi inputs within ~2 ms of baseline.

Verified byte-exact against all six public examples and edge cases
(`a1`, `a1000000`, adjacent same letters, 7-digit counts, 100k pairs).

[![make.fun · u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/kidomaruu/rle-decoder-py313-20261223/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/kidomaruu/rle-decoder-py313-20261223/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
