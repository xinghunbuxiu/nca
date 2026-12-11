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


## 8. Streaming reproduction and extended checkpoints

The deterministic generator now accepts `-` as its output target. In this mode it hashes each generated upstream-format line incrementally and does not write the corpus file. This avoids creating a multi-gigabyte temporary file while preserving the exact byte stream used by the upstream checksum.

The SEGMENTATION-11 workflow now:
- runs the 1,000,000-line checkpoint on ordinary pushes;
- permits a manually dispatched run at 1,000,000, 10,000,000, or 100,000,000 lines;
- uses digest-only streaming for all three sizes;
- keeps the full upstream output out of the repository and workflow artifacts.

Exact-head run `48752606157` for commit `6a7bd229b6f2b8493b787205a9adc66ca1ed5323` completed successfully in both Python and Node jobs. The Node log confirms:
- 1,000 lines: SHA-256 `be18b62b6f69cdab33a7e0dae0d9cfa869fda80ddc712221570f9f40a5878687`;
- 10,000 lines: SHA-256 `b9f7a8e75ef22a835685a52ccba7f7d6bdc99e34b010992cbc5864cd12be6892`;
- 100,000 lines: SHA-256 `22776e6d4b49fa294a0d0f349268e5c28808fe7e0cb2bcbe28f63894e494d4c7`;
- 1,000,000 lines: SHA-256 `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16`;
- `outputWritten=false`, confirming digest-only mode.

The 10-million and 100-million checkpoints are available as explicit manual verification choices but have not yet been run. The current verified scope remains 1 million values plus the seed, upstream six-case, Appendix B, raw-source, and strict-ingestion fixtures. This is not a full RFC 8785 conformance or production profile-freeze claim.


## 9. Deterministic binary64 differential extension

Exact-head SEGMENTATION-11 workflow run `48752775875`, for harness commit `3ee3a9d645db6c4da560e1cda89c5c4f5e5985a9`, completed successfully in both jobs.

The Python job also ran a reproducible differential corpus of 10,000 finite IEEE-754 binary64 bit patterns. It used a fixed xorshift64* seed and compared the exact canonical number tokens emitted by Python `rfc8785==0.1.4` and Node `canonicalize@5.1.0`. All 10,000 tokens matched byte-for-byte.

Recorded evidence:
- seed: `0x4E43415345473131`;
- input bit-pattern stream SHA-256: `c25cac556603bc9604edf561481f2580275297913344eca846690feb119cc90a`;
- canonical token stream SHA-256: `55623bdd8238180d19bf71cc99a79107f5817f06293e3675f01f1e09633fd6e3`;
- `finite_binary64_samples=10000`;
- `cross_runtime_exact_match=true`.

The run also completed the pinned seed vectors, upstream six-case corpus, RFC 8785 Appendix B samples, strict-ingestion cases, and the one-million-line streaming ES6 number corpus. The Node and Python jobs both reported SUCCESS.

This materially extends number-formatting differential evidence, but it is still a finite sampled test, not an exhaustive binary64 proof or a complete RFC 8785 conformance claim. The one-million-line ES6 generator checkpoint is a separate upstream-format reproduction test; it must not be described as one million independently compared canonicalization outputs.

The fixture JSON's original status field remains a historical statement from its creation and is not rewritten in place. This section records later validation evidence append-only. The profile remains provisional pending an explicit review of the full acceptance gate and a separately recorded freeze decision.
