# SEGMENTATION-03 Occurrence-Scoped Revision Cycle — Gate 01

Date: 2026-12-05  
Status: IMPLEMENTED / CI PASSED  
Classification: synthetic feedback/revision protocol; not semantic learning.

## Implementation

- Added `nca/segmentation03_revision.py` with `CandidateRevisionJournal`.
- Each feedback revision records the candidate ID, exact occurrence-scoped feedback event, prior and resulting occurrence status, previous revision digest, resulting hypothesis-store digest, and its own SHA-256 revision digest.
- Revisions form an append-only hash chain. Snapshot restore replays the event sequence and rejects altered revision records or a final store that does not match replay.
- The journal wraps the existing `CandidateHypothesisStore`; it does not replace or duplicate its occurrence-scoped evidence ledger.
- Added tests for exact-occurrence updates, same-surface context dependence, same-occurrence conflict, event-order preservation, deterministic replay, tamper detection, and invalid occurrence rejection.
- Added `experiments/run_segmentation03_revision_cycle.py`, which runs the existing raw-text proposer over three public synthetic observations, imports overlapping candidates, applies controlled feedback, and verifies replay.

## Exact CI

- Workflow run: [47493302109](https://github.com/xinghunbuxiu/nca/actions/runs/47493302109)
- Job: 145590686825
- Workflow-tested commit: `1984e6d42d2df9fb79c211ebcea57fb7e22c2253`
- Result: SUCCESS; 79/79 unit tests passed; all prior fixture, baseline, candidate-inventory, raw-proposer and revision-cycle runner steps completed.

## Controlled revision result

The raw proposer discovered the surface `山海风` in three different observations. Controlled feedback produced:

1. Occurrence A: `UNREVIEWED → SUPPORTED_HERE`.
2. Occurrence B: `UNREVIEWED → REJECTED_HERE`.
3. Candidate aggregate after steps 1–2: `CONTEXT_DEPENDENT`, with one supported, one rejected, and one unreviewed occurrence.
4. A contradictory judgment on occurrence A: `SUPPORTED_HERE → CONFLICT`; the aggregate becomes `CONFLICTING_OCCURRENCE_EVIDENCE`.
5. Snapshot restore replayed all three revisions identically. Three revision digests were retained.

The experiment uses synthetic explicit feedback. It proves that the journal preserves scoped transitions, order, conflict, and replay; it does not prove that the feedback is correct or that the system learned a linguistic rule.

## Limits

- No hidden gold labels were accessed.
- No final-heldout data was used.
- No occurrence segmentation accuracy was evaluated.
- No semantic understanding, lexical grounding, autonomous feedback generation, or cognitive-core integration is claimed.
- The proposer still discovers statistical substrings; the revision journal records evidence updates but does not generalize them into a global dictionary.

## Decision and next experiment

The occurrence-level evidence revision protocol is now executable and replayable. The next step is a separate occurrence decision experiment: given overlapping candidate hypotheses and scoped evidence, can the system return multiple candidates, a supported local unit, an explicit conflict, or UNKNOWN without globally promoting or deleting a surface? That decision layer must be evaluated separately from candidate inventory and feedback bookkeeping. Keep final-heldout sealed until the decision protocol and parameters are frozen.
