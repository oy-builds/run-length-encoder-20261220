[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/oy-builds/run-length-encoder-20261220/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/oy-builds/run-length-encoder-20261220/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder

Entry for the make.fun bounty "Fastest Run-Length Encoder".

`main.py` (Python 3.13, standard library only) reads the single
`.in` file from the input directory (`MAKEFUN_INPUT_DIR`, falling
back to `/input`), run-length encodes its one line of lowercase
letters — `aaabbc` becomes `a3b2c1`, a run of one still gets its
`1`, and a 900,000-letter run becomes e.g. `f900000` — and writes
the encoding to the matching `.out` file in the output directory
(`MAKEFUN_OUTPUT_DIR`, falling back to `/output`).

## How it is fast

Two paths, chosen by sampling the input:

- **Plain scan** (general case): one tight loop over the bytes.
  Single-digit counts are appended as raw bytes and longer counts
  come from a precomputed table, so the loop never formats a number
  for the short runs that dominate large inputs. No `re` import
  (its import cost alone would swamp the gain) and no per-run
  allocation.
- **Cached blocks** (periodic or long-run inputs): the line is cut
  into 256-byte blocks and each block's encoding is memoised.
  Alternating letters, a repeated alphabet, or one giant run repeat
  nearly every block, turning a full scan into dict hits. The last
  run of each block stays pending until the next block shows
  whether it continues, so runs crossing block boundaries merge
  exactly.

For inputs of 16 KiB or more, 96 evenly spaced blocks are sampled;
if at least 30% are repeats or single-letter blocks, the cached
path is used, otherwise the plain scan. Both paths are exact for
every run length, and the output is deterministic.
