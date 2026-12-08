# LEARNING-CYCLE-02 — CI-FAILURE-01

## Detection

- Workflow: NCA 3.0 resumable learning cycle 02
- Run ID: 47336717047
- Tested commit: 1f5fc13d7b456cc9a6bb012a77d11a24802e1255
- Result: failure in the focused unit-test step; experiment step was skipped.

## Failure 1 — callback invocation count assertion

The test expected two environment calls after checkpoint restore, but the callback was shared across the pre-checkpoint execution and the post-restore continuation. The correct total is three: one before pause plus two after resume. This was a test accounting error; the executed test IDs and ledger equivalence assertions were not the failing conditions.

## Failure 2 — pause state expectation

The test expected a newly created ACTIVE cycle to reject pause. The lifecycle contract intentionally permits ACTIVE -> PAUSED. The test was corrected to verify that the first pause succeeds and a repeated pause while already PAUSED is rejected.

## Correction

Both assertions were corrected in a later commit. The failure remains preserved here and is not overwritten. Revalidation must use the new exact branch HEAD and report the resulting Push/PR workflow IDs.
