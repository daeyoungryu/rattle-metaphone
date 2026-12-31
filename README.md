# rattle-metaphone

Produce a pair of Double Metaphone keys per lowercase ASCII word. The second key is empty when identical to the first. The specialized Python path retains the upstream rule engine and bypasses Unicode normalization for this domain. No support for phrases, spaces, punctuation or transliteration.

Pass a list or tuple of up to 100,000 words, each containing 1–128 letters from a to z. The newline-separated input limit is 8,000,000 bytes. The timing input consists of n synthetic ten-letter words. Imports and input generation are excluded. Each Python path constructs a DoubleMetaphone engine per word inside the timed call.

## Quick start

~~~python
from rattle_metaphone import encode_many
assert encode_many(['robert','rupert']) == [('RPRT', ''), ('RPRT', '')]
~~~

## Install

Use Python 3.10+ on Linux x86-64 with AVX2. Source builds require the [pinned unofficial rattleup release](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496) on PATH. Verify SHA-256 of the Linux archive before extracting it:
`71fce15c5c67b74e81a5236d9e5d1a3018adb6ad7244cd82bafa6cd810b3d78f`.
Keep the bundled compiler, library and notices together. In a virtual environment, run:

~~~sh
python -m pip install .
~~~

The wheel packages its own worker and toolchain notices. Each nonempty call starts a process. Use trusted local inputs. Small jobs may be faster in Python.

## Scope of verification

The total Rattle helper proves that the bounded length equals the input up to the cap and the cap above it. The worker checks each word against that bound. The phonetic rules are only differentially tested. The build uses `rattle-run --proved --release`. Differential tests cover the algorithm, I/O and Python adapter. The proof applies only to the length helper. This is a mixed Rust-dialect and Rattle-dialect implementation.

## Reproduce

The reference is [metaphone 0.6](https://pypi.org/project/metaphone/0.6/). The scope is limited to the ASCII subset described above. The rule engine follows the Double Metaphone algorithm by Lawrence Philips. For compatibility with Metaphone 0.6, an ambiguous GH can repeat the preceding emission. No upstream implementation or dataset is bundled.

From a clean checkout with Python 3.12 and rustc 1.90.0 on PATH, run:

~~~sh
python -m pip install '.[test]'
python -I test_api.py
python -I test_api.py --bench
~~~

The benchmark generates deterministic inputs before timing. Every call is checked against the upstream result. Both compiled paths include conversion, process launch, I/O and output construction. The Rust control uses the same kernel with dialect declarations and proof annotations removed. The test command prints raw nanosecond samples. Shared host timings vary.

## Measurements

Wall time in milliseconds on one shared Linux x86_64 host. Python 3.12.16, rustc 1.90.0 (1159e78c4 2025-09-14), Rattle 3237c1496. Each time is the median of 16 calls. The last columns show the minimum speedup and time saved across four blocks, using the faster of the two Python medians in each block.

| n | Upstream | Specialized Python | Rust | Rattle | Min speedup | Min saved (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 16 | 0.2133 | 0.1535 | 9.6382 | 7.4436 | 0.0147x | -10.266 |
| 4000 | 277.6352 | 244.9980 | 40.4264 | 32.4024 | 3.5972x | 59.461 |

The large-input target is at least 2x speedup and 10 ms saved in every block. Startup dominates small inputs. Differences between the two compiled builds on this host do not establish a general speed advantage for either language.
