# NCA-2.0z-EVENT-ANCHOR-03 — Signed Event Ledger Integration

## Identity
- Experiment: NCA-2.0z-EVENT-ANCHOR-03
- Date: 2026-12-03
- Scope: connect the 2.0z lifecycle event stream to the existing signed append-only ledger and externally retained checkpoints
- Status: implementation and tests committed; CI verification pending

## Research question
Can the existing NCA signed ledger and external checkpoint machinery detect a lifecycle snapshot that omits rejected-only events, and distinguish a matching but unanchored event stream from a fully checkpointed history?

## Architecture choice
Do not create a second hash-chain implementation. Reuse:
- `nca/signatures.py` for canonical signed Ed25519 envelopes and per-source hash chains
- `nca/ledger.py` for fsynced append-only JSONL and signed external checkpoints
- `nca/evidence_lifecycle.py` as the lifecycle/event source of truth

New adapter: `nca/evidence_lifecycle_ledger.py`.
- One lifecycle event is stored as one signed ledger envelope payload.
- Append is prefix-aware: an identical existing prefix is idempotent; divergent or longer ledger history is rejected.
- Verification restores/validates the lifecycle snapshot, compares every event with the signed ledger payloads, and separately evaluates checkpoint status.
- `fully_anchored` is true only when event equality holds and the existing ledger verifier returns `ANCHORED`.
- A valid signature chain without an external checkpoint is not reported as fully anchored.

## Tests added
File: `tests/test_evidence_lifecycle_ledger.py`.
1. Rejected-only event removed from a snapshot is detected by comparison with the signed external ledger.
2. Matching event history without a checkpoint is reported as `NO_CHECKPOINT`; after checkpoint it becomes `ANCHORED`.
3. Re-appending an identical event prefix adds no duplicate records.
4. Divergent snapshot history is refused.
5. Truncating a ledger below a previously signed checkpoint is reported as `CHECKPOINT_MISMATCH`.

## Security interpretation
The event ledger signs the exact event payload and chains it to the preceding envelope. A separately retained checkpoint commits to a ledger sequence and head hash. This allows a verifier with the trusted key registry and independently retained checkpoint to detect a rewritten prefix, missing rejected-only events, and truncation below the anchored sequence.

It does not prove:
- that source statements are true;
- that a source identity corresponds to a unique human or independent observer;
- trusted wall-clock time;
- that the checkpoint authority is operationally independent or uncompromised;
- distributed consensus, availability, or automatic recovery;
- completeness of events newer than the latest checkpoint.

A signed tail after the latest checkpoint remains explicitly unanchored. If both ledger and checkpoint are rewritten inside the same compromise domain, this design cannot establish the prior history. External checkpoint custody is a system requirement, not an implementation detail.

## Verification
- Adapter commit: `da3453a1a0b4d78751c25149c826723e619ef2fb`.
- Initial tests commit: `d61ab8e954a27a2c41c2c25c29ef344e0ec66759`.
- Verifier status propagation fix: `9ea8de0b4f0260ed3531bdaf47eeab82a4736b85`.
- Truncation fixture/assertion correction: `fa4c433648a0098ae3d27712040f7344e8975029`.
- Push/PR CI for the latest test head must both pass before this experiment is marked verified. Earlier CI on intermediate commits is not a substitute for the exact final SHA.

## Non-goals
No production cognitive-cycle integration, no changes to inference/fusion/learning behavior, no merge of PR #41, and no claim of tamper-proof or truth-verifying cognition.


## Dated failure record — 2026-12-03

- Initial test commit `d61ab8e954a27a2c41c2c25c29ef344e0ec66759` failed Push CI #47013629945. The new truncation test wrote the two-character sequence `\\n` rather than a real newline; `read_envelope_log` correctly rejected the malformed JSONL line as incomplete. 426 tests ran with one error. This was a test-fixture defect, not a ledger-integrity failure.
- Corrected test commit: `fa4c433648a0098ae3d27712040f7344e8975029`. It writes a real newline and asserts the truncated ledger no longer matches the lifecycle event sequence.
- A separate verifier correction in `9ea8de0b4f0260ed3531bdaf47eeab82a4736b85` preserves explicit ledger/checkpoint failure statuses (including `CHECKPOINT_MISMATCH`) instead of masking them as a generic event mismatch.
- The failed run remains permanent evidence. Final verification is pending exact-SHA Push and PR CI for the corrected test head and the subsequent experiment archive commit.

- The intermediate verifier-status commit `9ea8de0b4f0260ed3531bdaf47eeab82a4736b85` also failed Push CI #47013668880 and PR CI #47013677180 for the same still-unfixed newline fixture. It did not introduce a second defect; the fixture correction followed in `fa4c433648a0098ae3d27712040f7344e8975029`.
- Added a sixth test in `d054d182e22ba336914e3c816597c3081f8fa95b`: a valid signed tail added after the latest external checkpoint must remain `UNANCHORED_TAIL` and must not set `fully_anchored`.


## Verification amendment — 2026-12-03

- Six focused tests are now present, including the additional post-checkpoint signed-tail case: a valid event appended after the latest external checkpoint must report `UNANCHORED_TAIL`, preserve `history_matches=true`, keep `fully_anchored=false`, and report one unanchored entry.
- Exact code/test HEAD `d054d182e22ba336914e3c816597c3081f8fa95b`: Push CI #47013929645 and PR CI #47013935824 both passed. The workflow completed the full unit-test and research-evaluation pipeline, including the lifecycle evaluator/artifact steps.
- Exact archive HEAD `6c0e21da1f91271978b5f18beb0bca557958afbf`: Push CI #47013944974 and PR CI #47013954189 both passed.
- The initial literal-backslash-newline fixture failure remains recorded above; it is not erased by the corrected runs.
- Conclusion: EVENT-ANCHOR-03 is verified for the tested local signed-ledger/checkpoint model. It does not prove source truth, identity uniqueness, independent checkpoint custody, or protection against compromise of both the ledger and checkpoint domains.


## Final verification amendment — append hardening

- Exact code/test HEAD: `66937fade02fcce21e651fd9310b4d2e1838942a`.
- Push CI #47014925061 and PR CI #47014930718 both completed successfully.
- The focused lifecycle-ledger suite now contains eight tests: the original six history/anchor cases plus two append-path hardening cases.
- New case 1 mutates the in-memory lifecycle event sequence and confirms append refuses to sign invalid lifecycle history and creates no ledger file.
- New case 2 tampers with an existing envelope signature and confirms even an idempotent append re-verifies and rejects the corrupted signature chain.
- Append now restores/validates the lifecycle snapshot before signing, and validates an existing signature chain before comparing prefixes or returning an idempotent result.
- Earlier fixture failures remain in this archive as historical failures; they are not erased by this successful exact-head run.
- Conclusion: the adapter's tested append path now rejects invalid in-memory lifecycle state and corrupted existing signatures. This still does not provide multi-writer locking, trusted time, independent custody, or proof of source truth.
