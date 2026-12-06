# SEGMENTATION-11 — deterministic binary64 differential validation 01

Date: 2026-12-06
Status: IMPLEMENTED; CI RESULT PENDING

## 1. Purpose

Add a reproducible cross-runtime differential test over exact IEEE-754 binary64 bit patterns. The same finite values are reconstructed independently by Python and Node, then their JCS number tokens are compared byte-for-byte.

This tests a high-risk JCS boundary: number-to-string conversion. It does not test cognition, learning, adjudication quality, or semantic truth.

## 2. Deterministic generator contract

- Generator: xorshift64*.
- Initial state: `0x4E43415345473131`.
- State recurrence, in order:
  1. `state ^= state >> 12`
  2. `state ^= (state << 25) & 0xffffffffffffffff`
  3. `state ^= state >> 27`
  4. mask state to 64 bits
  5. output word = state multiplied by `0x2545F4914F6CDD1D`, modulo 2^64
- Each output word is interpreted as big-endian IEEE-754 binary64.
- Exponent field `0x7ff` is excluded from this positive corpus because it represents NaN or infinity, which are covered by explicit rejection fixtures.
- Collect exactly 10,000 finite values.
- Preserve the seed, recurrence, sample count, input-word SHA-256, and canonical-token SHA-256 in test output.

The generator uses integer operations only. It does not depend on Python's or Node's built-in random-number generator.

## 3. Cross-runtime comparison

The Python test uses pinned `rfc8785==0.1.4` to serialize each reconstructed float. It sends the exact 16-hex-digit words to a small Node runner, which reconstructs each float from its eight bytes and uses pinned `canonicalize@5.1.0`. The Python test compares the ordered token arrays exactly.

CI's Python job now provisions Node.js 22 and the pinned Node canonicalizer so the comparison happens in one job, rather than inferring agreement from two unrelated green jobs. The existing independent Node job remains in place.

## 4. Boundaries and interpretation

- A passing run demonstrates exact agreement for this deterministic 10,000-value sample only.
- It is not a statistical proof, a complete RFC 8785 conformance result, or a substitute for the official ES6 number corpus.
- The 100-million-value upstream corpus has not been downloaded or run. The practical next step is to reproduce the upstream generator and validate published prefix checksums at staged sizes (10k, 100k, 1m) before considering a full run.
- No canonicalization profile freeze, digest envelope, production helper, SEG-10 migration, or change to learning/cognition behavior is authorized by this test.

## 5. Files

- `experiments/segmentation11_jcs_binary64_diff.mjs`
- `experiments/test_segmentation11_jcs_vectors.py`
- `.github/workflows/segmentation11-jcs.yml`

CI result is pending at the time this record is written. The result must be appended without rewriting this record.
