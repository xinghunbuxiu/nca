# SEGMENTATION-11 — official ES6 number corpus reproduction 01

Date: 2026-12-06
Status: IMPLEMENTED; CI RESULT PENDING

## 1. Source and corpus contract

The sequence is taken from the upstream `cyberphone/json-canonicalization` testdata README and its documented `numgen.js` / `numgen.go` algorithm. The upstream published the first-prefix SHA-256 checksums and byte counts.

The source corpus is 100,000,000 lines in its complete form. Each line is:
`lowercase-hex-ieee754,expected-ECMAScript-number-token\n`.

The full generated text is approximately 4,036,326,174 bytes (about 4.04 GB, decimal) before gzip. The NCA CI run deliberately validates the 100,000-line prefix (about 4.03 MB), not the full corpus.

## 2. Reproduction implementation

File: `experiments/segmentation11_official_es6_number_corpus.mjs`.

The generator follows the published sequence:
1. 200 fixed IEEE-754 bit patterns.
2. 2,000 consecutive positive subnormal bit patterns starting at `0x0010000000000000`.
3. Repeated SHA-256 of a 32-byte state block initially all zero.
4. Interpret each digest as four little-endian uint64 words; skip zero and non-finite values.
5. Serialize each finite value as an ECMAScript JSON number token, normalize negative zero to `0`, and emit the bit pattern in lowercase hexadecimal.
6. Hash the exact uncompressed ASCII line stream, including each LF byte.

The implementation is a local reproduction of the documented upstream algorithm, not a vendored upstream executable. The fixed static bit patterns and algorithm are attributed to WebPKI.org / cyberphone JSON Canonicalization Scheme testdata. Upstream source is Apache-2.0; the NCA reproduction carries that attribution.

## 3. Published prefix checkpoints

| Lines | Expected SHA-256 | Expected bytes |
|---:|---|---:|
| 1,000 | `be18b62b6f69cdab33a7e0dae0d9cfa869fda80ddc712221570f9f40a5878687` | 37,967 |
| 10,000 | `b9f7a8e75ef22a835685a52ccba7f7d6bdc99e34b010992cbc5864cd12be6892` | 399,022 |
| 100,000 | `22776e6d4b49fa294a0d0f349268e5c28808fe7e0cb2bcbe28f63894e494d4c7` | 4,031,728 |
| 1,000,000 | `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16` | 40,357,417 |
| 10,000,000 | `b9f8a44a91d46813b21b9602e72f112613c91408db0b8341fb94603d9db135e0` | 403,630,048 |
| 100,000,000 | `0f7dda6b0837dde083c5d6b896f7d62340c8a2415b0c7121d83145e08a755272` | 4,036,326,174 |

The current CI gate runs 100,000 lines and verifies all checkpoints reached by that prefix (1k, 10k, 100k). A later separately authorized run may extend to 1,000,000. The 10m/100m stages are not scheduled automatically because of their storage and runtime cost.

## 4. Scope and interpretation

A matching prefix digest proves that this local generator emitted the same exact byte sequence as the published prefix for the checked range. It does not, by itself, prove that either JCS library canonicalizes every JSON structure correctly. The existing Python/Node differential and JCS vector suites remain separate checks.

The test does not authorize:
- JCS profile freeze;
- production digest-envelope design;
- SEG-10 migration or rewriting;
- any cognition, learning, adjudication, calibration, or Final Held-out changes.

CI result is pending when this record is created. Append the observed result and any failure/correction without rewriting this record.


## 5.1. Append-only CI result

CI run `47614750150`, head `ccf53ac2454a7f2370dd4d06236ac747ed7bda25`, completed with both jobs SUCCESS. Node 22.23.5 reproduced the three published checkpoints exactly:

- 1,000 lines: 37,967 bytes; `be18b62b6f69cdab33a7e0dae0d9cfa869fda80ddc712221570f9f40a5878687`.
- 10,000 lines: 399,022 bytes; `b9f7a8e75ef22a835685a52ccba7f7d6bdc99e34b010992cbc5864cd12be6892`.
- 100,000 lines: 4,031,728 bytes; `22776e6d4b49fa294a0d0f349268e5c28808fe7e0cb2bcbe28f63894e494d4c7`.

The full 100m corpus and the 1m checkpoint have not been run. Profile status remains PROVISIONAL.


## 5.2. Bounded-memory generation and expanded checkpoint

The generator was changed to write output in bounded 4,096-line buffers rather than retaining the entire corpus in memory. This keeps the implementation suitable for larger prefix runs without allocating the full 40 MB / 400 MB / 4 GB output in one concatenated buffer.

CI has been expanded from 100,000 to 1,000,000 values. This includes the published 1,000,000-line checkpoint (40,357,417 bytes; SHA-256 `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16`). Workflow run `47614822613` is queued at the time of this amendment; no result is claimed until its completed jobs and logs are inspected.


## 5.3. Append-only 1,000,000-line CI result

Workflow run [47614867347](https://github.com/xinghunbuxiu/nca/actions/runs/47614867347), exact head `3d1e7841657c6f2d0ee645a481ccd3ad7c3a772e`, completed successfully. Both `node-reference` and `python-reference` jobs report SUCCESS; the Node step “Reproduce official ES6 number corpus through 1,000,000 values” also reports SUCCESS. The generator's in-process assertions therefore verified the published checkpoints at 1k, 10k, 100k, and 1m, including the 1m checkpoint of 40,357,417 bytes and SHA-256 `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16`.

This result closes the bounded 1m prefix reproduction only. The 10m and 100m checkpoints remain unrun; the 4.04 GB full corpus is not downloaded or generated. The JCS profile remains PROVISIONAL. No cognition/learning, SEG-10, calibration, adjudication, or Final Held-out data was modified or accessed.
