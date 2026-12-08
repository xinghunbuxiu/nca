# SEGMENTATION-11 — upstream JCS corpus and Appendix B validation 01

Date: 2026-12-06  
Status: UPSTREAM AND APPENDIX-B TESTS PASS; STRICT NODE INGESTION CHECK PENDING

## 1. Pinned upstream corpus

Added six input/output pairs from `cyberphone/json-canonicalization`, pinned to upstream commit `32a48195b9b20fe67b1795e39e4509f14d860b45`:
- arrays
- french
- structures
- unicode
- values
- weird

Both source and expected-output blob identifiers are retained in `NCA-SEG11-UPSTREAM-CORPUS-01.json`. This is a distinct upstream corpus, not a rewrite of the manually authored seed vectors.

## 2. RFC 8785 Appendix B

Added 26 binary64 samples in `NCA-SEG11-RFC8785-APPENDIX-B-01.json`. The test harness constructs values from exact 8-byte IEEE-754 bit patterns, rather than relying on decimal parser round-tripping. Coverage includes positive/negative zero, smallest subnormal values, largest finite values, integer precision boundaries, exponent thresholds, difficult rounding values, and non-finite rejection.

The RFC's safe-integer note is an application-level recommendation, not a constraint on JCS number serialization itself. Therefore Appendix B tests binary64 values directly and does not route them through NCA's stricter proposed record-ingestion policy.

## 3. Two-runtime results

Workflow run `47613042532` completed successfully:
- Python `rfc8785==0.1.4`: existing seed vectors, six upstream cases, and 26 Appendix B samples passed.
- Node `canonicalize@5.1.0`: same upstream cases and Appendix B samples passed.

This establishes agreement for the checked corpus only. It is not a full RFC conformance claim and does not authorize profile freeze.

## 4. Node strict-ingestion work

Added `jsonc-parser@3.3.1` as a pinned parser dependency for duplicate-aware JSON syntax inspection. The Node harness now attempts to reject duplicate object keys, invalid JSON, lone surrogate values, and integers outside the proposed safe-integer ingestion range before calling the JCS serializer.

The strict parser was added after the above successful two-runtime run. Its dedicated workflow run `47613088841` was queued/in progress at the time of this report. Its result is pending and must be evaluated separately. `jsonc-parser` is used only for ingestion validation, not as a canonicalizer.

## 5. Remaining boundaries

- No large 100-million-value ES6 number corpus has been run. Upstream documents such a corpus and checksums, but this experiment has not downloaded or reproduced it.
- No production canonicalization helper or digest envelope has been implemented.
- No profile freeze.
- No SEG-10 ledger migration or rewrite.
- No cognition/learning, source posterior, human adjudication, or Final Held-out data was changed or accessed.


## 6. Strict Node ingestion result

The dedicated run `47613088841` completed with both jobs SUCCESS. The Node harness rejected all seven current negative input fixtures using the duplicate-aware syntax parser plus Unicode-scalar and safe-integer checks. The Python job also remained green.

This closes the current fixture-level Node duplicate-key and invalid-input check. It does not establish a general parser security proof or complete I-JSON conformance.


## 7. Exact-head CI confirmation

After the strict Node parser and state/log updates, workflow run `47613144335` completed successfully in both jobs. Python and Node are both SUCCESS. Node's seven negative fixtures passed with `jsonc-parser@3.3.1`; canonicalization remains delegated to `canonicalize@5.1.0`.

The tested scope is bounded: seven hand-authored positive vectors, six pinned upstream input/output cases, 26 RFC Appendix B binary64 samples, four raw-source digest cases, and seven negative inputs. No complete RFC conformance or production readiness claim is made.
