# NCA-2.0z-EVENT-HISTORY-02 — Duplicate and Omitted Events

## Identity
- Experiment: NCA-2.0z-EVENT-HISTORY-02
- Date: 2026-12-02
- Scope: event replay consistency and limits of snapshot completeness
- Status: verified after validation-order correction; original failure retained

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


## Dated amendment — 2026-12-02 CI failure and validation-order correction

- The original test commit `33d2f63d5a9fe94ac3d5527386f1b66b82ec5937` failed both Push CI #46913644614 and PR CI #46913660414: 421 tests ran, one failed. The duplicate-observation test received `evidence introduction events violate creation order` instead of the more specific `evidence record has multiple introduction events`.
- The same single test failure persisted on subsequent documentation/update heads `418afa20b4a720089836a69878fe1c732e9ab4dc` (Push #46913713384; PR #46913732233) and `8a3cd4a201ba3a64a2f4e8683ad84858ea066877` (Push #46913771461).
- Classification: validator precedence defect / overly broad error classification. The duplicate event was rejected, so this failure does not show that a duplicate was accepted. It shows the validator checked creation order before the already-introduced ID condition.
- Corrective commit: `13928c6d9620cd6dbf9a356798becb03c0039a9f`. It checks whether an evidence ID has already been introduced before checking the next sequential ID, preserving the distinct duplicate-event diagnostic.
- Verification: corrective code commit `13928c6d9620cd6dbf9a356798becb03c0039a9f` passed Push CI #46914741516 and PR CI #46914755953. Follow-up docs heads `eb1f707487242524b0bfb9d97645af1c345d7b20` and `b35fc4b9dd0444565a74eab5a764c53901bbcc25` also passed both Push/PR CI (#46914782167/#46914801347 and #46914868369/#46914887104). The duplicate-event diagnostic-order test is now verified on the corrected code.


## Final verification amendment — 2026-12-03

The corrective implementation is verified. Push CI #46914741516 and PR CI #46914755953 both completed successfully for code commit `13928c6d9620cd6dbf9a356798becb03c0039a9f`. Documentation-only follow-up commits also passed Push and PR workflows. The failed original runs remain part of the permanent record; the experiment is closed as fixed and verified, not as if the initial attempt had passed.
