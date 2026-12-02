# NCA-2.0z-EVENT-HISTORY-02 — Duplicate and Omitted Events

## Identity
- Experiment: NCA-2.0z-EVENT-HISTORY-02
- Date: 2026-12-02
- Scope: event replay consistency and limits of snapshot completeness
- Status: tests committed; CI verification pending

## Context
The prior experiment NCA-2.0z-EVENT-ORDER-01 found that event sequence continuity did not enforce evidence introduction chronology. The fix in commit `47d65632f64e9082d82bc5ecc8908d68b404e2b8` passed both Push CI #46912456808 and PR CI #46912470708.

## Questions
1. Does restore reject duplicated observation introductions?
2. Does restore reject duplicated retraction transitions?
3. Does restore reject omission of an event required to explain a retained evidence record?
4. Can restore detect deletion of a rejected-observation event, which creates no evidence record?

## Added tests
Commit: `33d2f63d5a9fe94ac3d5527386f1b66b82ec5937`.
- `test_restore_rejects_duplicate_observation_event`
- `test_restore_rejects_duplicate_retraction_event`
- `test_restore_rejects_omitted_observation_introduction`
- `test_restore_cannot_detect_omitted_rejected_observation_event`

The first three tests expect invalid lifecycle histories to be rejected. The fourth is an intentional limitation-characterization test: it removes a rejected-only event and verifies restore accepts the remaining empty ledger.

## Security and integrity interpretation
The event list is append-only by API convention, but a plain snapshot has no cryptographic commitment or external checkpoint. A deleted rejected-observation event leaves no evidence record whose presence can expose the deletion. Therefore restore can validate internal consistency of the supplied snapshot, but cannot prove that the supplied history is complete or untampered.

This is not a reason to weaken the tests. It defines a separate future requirement: event hash chaining plus an externally retained checkpoint/anchor, with explicit caveats about key custody and distributed trust. A local hash chain alone is insufficient if an attacker can rewrite both the snapshot and its chain head.

## Verification
- Push/PR runs for commit `33d2f63d5a9fe94ac3d5527386f1b66b82ec5937`: pending lookup at record creation.
- Do not call this experiment passed until both workflows for the exact commit SHA complete successfully.
- Preserve any failures, logs, artifacts, and subsequent corrections as additional records rather than overwriting this document.

## Limits
This experiment does not implement tamper-evident storage, external anchoring, trusted timestamps, distributed consensus, authorization, independent sources, or truth verification.
