# SEGMENTATION-10 Append-only Independent Adjudication Ledger 01

Date: 2026-12-05
Status: IMPLEMENTED — exact-head CI pending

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
