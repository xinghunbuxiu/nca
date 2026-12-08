# QUESTION-TO-HYPOTHESES-03 — RESULT-02

Status: dedicated Push and PR workflows passed; full NCA CI pending at time of writing.

## Controlled split

- Training observations: 2 (`train-a`, `train-b`)
- Training source IDs: 2
- Held-out observations: 3 (`heldout-match`, `heldout-challenge`, `heldout-unknown`)
- Held-out source IDs: 3; no overlap with training source IDs
- Held-out material passed to generator: false
- Generated structural hypotheses: 4

## Observed outcomes

- One hypothesis: SUPPORTS (1 support, 0 challenges)
- One hypothesis: MIXED_SUPPORT_AND_CHALLENGE (1 support, 1 challenge)
- Two hypotheses: UNKNOWN because their exact anchors did not occur in held-out material
- Evidence observation IDs are retained for every observed match/challenge.
- Left-to-right majority baseline: 1/2 = 0.50
- Right-to-left majority baseline: 2/2 = 1.00

This tiny fixture is intentionally not a benchmark and does not justify selecting a general winner. The mixed result is preserved rather than collapsed into a pass/fail label. UNKNOWN remains distinct from challenge.

## Validation

- Tested HEAD: `d86563a7aa6f77a68c85fef6082d8f31e815c7d0`
- Dedicated Push: run `47356151596` — success; focused tests and controlled experiment passed.
- Dedicated PR: run `47356159980` — success.
- Full NCA PR CI: run `47356159988` — pending at time of writing.
- Earlier failures are preserved:
  - `CI-FAILURE-01.md`: missing Observation content hashes in fixtures.
  - `CI-FAILURE-02.md`: evaluator used opaque candidate ID instead of literal candidate value and did not enforce source split.

## Interpretation and limits

The evaluator now demonstrates that the fixed local-context grammar can receive mixed held-out evidence, retain a challenge instead of hiding it, and report UNKNOWN when an anchor is absent. The majority baseline is reported separately and is stronger on one direction in this fixture, so the generated rules do not demonstrate overall superiority.

No semantic meaning, grammar, causality, truth, or open-domain language generalization was established. Source IDs are caller declarations, not authenticated proof of independent authorship. No hypothesis is promoted to VERIFIED.
