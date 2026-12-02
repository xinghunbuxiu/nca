# NCA-2.0z Event-Order Integrity Experiment

## Identity

- Experiment: NCA-2.0z-EVENT-ORDER-01
- Date: 2026-12-02
- Status: FIX IMPLEMENTED; verification pending on corrected commit
- Scope: isolated evidence-lifecycle snapshot restoration; no production cognitive-cycle integration

## Question and hypothesis

Can a snapshot reorder two valid observation events while keeping event sequence numbers contiguous, and still be accepted by restore?

Expected safe behavior: evidence IDs are introduced in monotonically increasing creation order. An event history that introduces `ev-000002` before `ev-000001` must be rejected.

## Test method

- Create two valid observations with IDs `ev-000001` and `ev-000002`.
- Swap their event payloads while retaining sequence numbers 1 and 2.
- Attempt snapshot restoration.
- Require a `ValueError` indicating a creation-order violation.
- A second test swaps a correction event before its original observation and requires rejection.

## Original failure — retained

- Test commit: `b929f85d39c284718147cb77f7ef114e6e85f3a1`.
- PR CI: [#46912191184](https://github.com/xinghunbuxiu/nca/actions/runs/46912191184), conclusion: FAILURE.
- Full suite: 417 tests; 1 failure.
- Failing test: `test_restore_rejects_observation_events_out_of_evidence_id_order`.
- Exact failure: `AssertionError: ValueError not raised`.
- Interpretation: the restore validator enforced contiguous event sequence numbers and record identity, but did not enforce that evidence introduction events follow evidence ID creation order.
- Classification: implementation defect, not an invalid test fixture. The test mutates only the event payload order and keeps the event sequence numbers contiguous; both observations remain otherwise valid.
- The original failed CI run and test are intentionally retained. Do not rewrite this result as a pass.

## Corrective change

- Fix commit: `47d65632f64e9082d82bc5ecc8908d68b404e2b8`.
- Added chronological evidence-introduction validation: OBSERVED and CORRECTED introductions must consume the next sequential evidence ID.
- Added active-evidence tracking during event replay: a record can be retracted or corrected only while active; correction closes the prior record and introduces the replacement.
- Hardened malformed event-type handling to reject non-string types without leaking a Python type error.
- Moved duplicate-ID checking after record type/string validation to avoid unsafe access/hash assumptions.

## Verification

- Push CI: [#46912456808](https://github.com/xinghunbuxiu/nca/actions/runs/46912456808), pending at the time this record was written.
- PR CI: [#46912470708](https://github.com/xinghunbuxiu/nca/actions/runs/46912470708), pending at the time this record was written.
- Final disposition remains PENDING until both runs complete successfully and their tested commit SHA is confirmed.

## Limits

This experiment tests chronological consistency of one in-memory/snapshot event log. It does not establish trusted timestamps, tamper-proof storage, distributed ordering, authorization, source independence, or truth of observations.
