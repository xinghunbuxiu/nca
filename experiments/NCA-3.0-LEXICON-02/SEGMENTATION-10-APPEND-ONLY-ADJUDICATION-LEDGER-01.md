# SEGMENTATION-10 Append-only Independent Adjudication Ledger 01

Date: 2026-12-05
Status: PASS — synthetic append-only evidence ledger gate only

## Research question

Can independent feedback be accepted only when bound to the exact inquiry that was committed, while preserving disagreement, uncertainty, and full history?

## Protocol

- SEGMENTATION-09 blind inquiry packets are reduced into a canonical manifest containing inquiry ID, target ID, raw-text digest, and question. The manifest is SHA-256 committed.
- Each response event binds the manifest digest, inquiry ID, target ID, adjudicator ID, answer, unique event ID, sequence number, previous event hash, and event hash.
- Duplicate event IDs and repeated answers from the same adjudicator for the same inquiry are rejected.
- UNIT, NOT_UNIT, and UNSURE are accepted. UNSURE remains UNKNOWN.
- Different adjudicators disagreeing creates CONFLICT. Agreement is recorded as multi-adjudicator agreement, not proof of truth. A single answer is not verified gold.
- The ledger is append-only by API and hash-chained; tampering/reordering is detected.

## Calibration boundary

This stage does not convert adjudicator responses into trusted calibration labels. It does not update SEGMENTATION-06 source posteriors. Adjudicator competence and independence are not established by distinct IDs. Every result remains unverified external evidence until a separate adjudicator-validation process exists.

## Validation

Synthetic tests cover inquiry digest binding, unknown inquiry/invalid answer rejection, duplicate adjudicator rejection, conflict retention, UNSURE, non-promotion of agreement, hash-chain tampering, manifest tampering, and duplicate event IDs. No real human feedback or final-heldout data is used.


## Exact-head CI verification

Corrected code/test/workflow head: 916b1c295b560fdfdba21ee0358302f3c93c8fea.

- Push workflow [47539895811](https://github.com/xinghunbuxiu/nca/actions/runs/47539895811): SUCCESS, **202/202 tests passed**.
- PR workflow [47539899825](https://github.com/xinghunbuxiu/nca/actions/runs/47539899825): SUCCESS, **202/202 tests passed**.
- Synthetic runner appended three events. Two independent reviewers disagreed on one inquiry, which remained CONFLICT; a separate UNSURE answer remained UNKNOWN. The hash chain validated.
- No response was promoted to trusted gold, and SEGMENTATION-06 calibration was not updated.
- Final-heldout remains sealed. This gate validates protocol mechanics, not adjudicator competence or truth.
