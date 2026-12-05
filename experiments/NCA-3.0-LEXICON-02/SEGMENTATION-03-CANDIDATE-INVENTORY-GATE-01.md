# SEGMENTATION-03 Candidate Inventory Gate 01 — validation result

Date: 2026-12-05
Classification: POSITIVE CANDIDATE-COVERAGE RESULT / NOT SEGMENTATION
Final held-out: SEALED_NOT_EVALUATED

## Question

Can the frozen raw-substring candidate discovery method recover the target expression inventory when candidate inventory discovery is evaluated separately from occurrence segmentation?

## Fixture

- Seed: 20261207.
- Train: 26 observations; Validation: 12; Final Held-out: 12.
- Observation ID overlap: 0; generation-family overlap: 0.
- Public rows contain only opaque ID and raw text.
- The validation fixture contains a deliberate ambiguity: the raw surface "山海风" is a target expression in one observation, while the same three characters cross a gold boundary in another observation ("山海" + "风铃").
- This is a controlled synthetic fixture, not a natural-language corpus.

## Verification and preserved failure

- Initial workflow run 47477295964, job 145539680924, exact commit 644262df62f0b184c8cde46e82519c78e9ce20b2: 31 tests ran, 30 passed, 1 errored. The fixture audit searched for the wrong family suffix. This test-oracle defect is preserved in SEGMENTATION-03-FIXTURE-CI-FAILURE-01.md.
- Corrected only the suffix selectors. Exact passing run: 47477349830, job 145539859086, commit b7dbbf84cb1fbeb02f8e8f92df8604ca92c22bec. 31/31 tests passed and all workflow steps succeeded.

## Validation result

Candidate method: frozen SEGMENTATION-01 candidate discovery 01; no parameter tuning.

- Gold expression types in validation: 8.
- Candidate surfaces emitted: 14.
- True candidate types: 8.
- False candidate types: 6.
- Missed candidate types: 0.
- Candidate type precision: 0.571.
- Candidate type recall: 1.000.
- Candidate type F1: 0.727.
- Empty inventory baseline: precision 0, recall 0, F1 0.

## Interpretation

This is the first direct measurement of candidate inventory coverage, separated from segmentation:
- The method proposed every target expression type in the validation inventory (100% type recall).
- It also proposed six non-target types (precision 57.1%).
- The ambiguity audit confirms why candidate inventory membership cannot determine every occurrence: "山海风" is a valid candidate type but must not be treated as a segment at every occurrence.
- This does not show that the learner can locate the correct occurrence boundary, resolve ambiguity, or understand meaning.

## Disposition

- Keep all 14 candidate hypotheses and their evidence; do not force a unique segmentation.
- Candidate inventory discovery is promising enough to continue as a separate stage, but candidate precision and occurrence grounding remain unresolved.
- Final-heldout remains sealed. No semantic learning, lexical grounding, natural Chinese segmentation, or NCA core integration is claimed.
