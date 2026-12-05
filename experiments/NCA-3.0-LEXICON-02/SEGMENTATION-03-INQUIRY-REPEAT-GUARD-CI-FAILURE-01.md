# SEGMENTATION-03 Inquiry Repeat Guard — CI Failure 01

Date: 2026-12-05  
Workflow: [47503390197](https://github.com/xinghunbuxiu/nca/actions/runs/47503390197)  
Job: `145622189090`  
Tested PR head: `c9fe1bf8f8e6a4bb916e46532cff767cfaf99784`  
Status: FAILED — PRESERVED

## Trigger

Added three tests for a missing repeat-inquiry guard:
- a pending inquiry must not be emitted again;
- an occurrence answered `UNSURE` must not be asked the identical question again without new context;
- if the only unresolved occurrence has already been asked, the policy must abstain.

## Failure

The focused test step ran 115 tests and reported `FAILED (errors=3)`. All three new tests raised:

`TypeError: select_maximum_overlap_inquiry() got an unexpected keyword argument 'prior_inquiries'`

The existing policy did not accept inquiry history, so it had no way to suppress duplicate questions. This is an API/behavior gap, not a fixture or CI infrastructure failure.

## Research significance

The earlier policy could repeatedly ask the same occurrence after an `UNSURE` answer, or duplicate a still-pending inquiry. Counting repeated questions as progress would inflate inquiry volume without reducing uncertainty.

## Correction plan

Add an explicit prior-inquiry history input to the deterministic selector. Skip exact candidate-occurrence keys that already have a committed inquiry. If every unresolved occurrence has already been asked, return `ABSTAIN` with a dedicated reason. Keep inquiry history append-only and preserve the failed run as a permanent negative experiment.
