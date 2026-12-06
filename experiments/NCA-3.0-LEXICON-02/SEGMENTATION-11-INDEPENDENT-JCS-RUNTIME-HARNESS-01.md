# SEGMENTATION-11 — independent JCS runtime harness 01

Date: 2026-12-06  
Status: HARNESS ADDED / CI VALIDATION PENDING

## 1. Purpose

Turn the provisional golden-vector seed into an executable, two-runtime check without writing an NCA-owned canonicalizer. This remains an isolated serialization experiment; it does not change cognition, article learning, SEG-10, adjudicator qualification, or source calibration.

## 2. Pinned implementations

- Python: `rfc8785==0.1.4`, the pure-Python RFC 8785 implementation published by Trail of Bits. API used: `rfc8785.dumps(value)`, which returns UTF-8 bytes.
- Node.js: `canonicalize@5.1.0`, the JavaScript implementation listed by RFC 8785 Appendix G. API used: default export `canonicalize(value)`; UTF-8 bytes are produced explicitly before SHA-256.
- CI runtime target: Python 3.11 and Node.js 22.
- Both package versions are exact pins in the workflow install commands; no floating dependency range is used.

The RFC 8785 Appendix G implementation list and upstream package documentation were reviewed before selecting these candidates. Package selection is not itself evidence that this fixture passed.

## 3. Added repository files

- `experiments/test_segmentation11_jcs_vectors.py`
- `experiments/segmentation11_jcs_vectors.mjs`
- `.github/workflows/segmentation11-jcs.yml`

The Python harness checks all seven positive canonical byte strings and digests, all four raw-source UTF-8 byte digests, and all seven negative ingestion cases. It rejects duplicate keys before dictionary materialization, rejects non-finite JSON constants, rejects invalid Unicode scalar strings, and applies the proposed safe-integer ingestion constraint.

The Node harness independently checks all seven positive canonical strings/digests and all four raw-source byte digests using the pinned JavaScript implementation.

## 4. Explicit test boundary

The Node harness currently does not test negative-input parsing. In particular, native `JSON.parse` accepts duplicate property names by retaining the last value, so it cannot be used as a duplicate-key rejection test. The Python strict-ingestion test covers those negative cases for this first harness; a separate duplicate-aware Node parser or a deliberately narrower cross-runtime negative test remains future work.

The unsafe-integer rule is an NCA profile ingestion constraint layered above JCS, not a claim that the canonicalize package itself rejects every such application-level value. The Python harness checks that constraint before canonicalization.

The seed corpus is still not a complete RFC 8785 suite. Exponent formatting, negative zero, and broader ECMAScript number edge cases remain outstanding.

## 5. CI and acceptance status

The new workflow is scoped to the SEGMENTATION-11 branch for push events and to pull requests targeting the research base branch. It runs the Python and Node harnesses in separate jobs.

At the time this report was written, no workflow result had yet been observed for the latest harness commit. Therefore:
- no vector is claimed as runtime-verified yet;
- no cross-runtime conformance PASS is claimed;
- no profile freeze is authorized;
- no production digest helper or digest envelope is authorized.

The next acceptance step is to inspect both job results at the exact workflow HEAD, preserve any failure, and only then consider adding official upstream conformance vectors and broader number-formatting coverage.

## 6. Scientific and project boundaries

This experiment establishes, at most, deterministic data interchange for the tested serialization cases. It does not establish semantic correctness, language understanding, learning, adjudicator competence, source independence, or truth. Final Held-out remains sealed. SEG-10 historical bytes and events remain unchanged.


## 7. Wiring correction and first dispatch

A static review found that the first Python harness revision pointed to a non-existent repository-root `fixtures/` directory. That incorrect commit remains in Git history; the fixture path was corrected in a subsequent commit before any test result was claimed. The corrected path resolves under `experiments/NCA-3.0-LEXICON-02/fixtures/segmentation11/`.

The corrected harness HEAD `02d5aa991436fe7a97af143b808afe92de39d6e7` triggered Push workflow run `47611498604`. Both jobs were QUEUED at the time of the status check. No PASS or FAIL is yet available.
