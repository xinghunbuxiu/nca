# SEGMENTATION-03 Candidate Hypothesis Store — Integration Gate 01

Date: 2026-12-05  
Status: PASS — protocol integration only

## Purpose

Connect the candidate inventory hypothesis layer to the occurrence-scoped feedback ledger without forcing a unique segmentation or promoting local feedback into a global vocabulary judgment.

## Implementation

- `nca/segmentation03_hypotheses.py` adds `CandidateHypothesisStore`.
- `tests/test_segmentation03_hypotheses.py` covers the combined protocol.
- The workflow now includes the integration tests in its test command and path filters.

The store retains candidate identity, raw surface, exact occurrence coordinates, and discovery evidence IDs. Candidate spans may overlap or be nested. Feedback is accepted only for a registered candidate occurrence and remains scoped to that observation/span.

A rejection does not delete a candidate occurrence or its discovery evidence. The same candidate surface can have supported evidence in one context and rejected evidence in another, yielding `CONTEXT_DEPENDENT`. Conflicting judgments for one occurrence remain `CONFLICT`; `UNSURE` remains `UNKNOWN`. Snapshot/restore preserves candidate occurrences and the full append-only feedback history.

## Validation

- Workflow: `47478138246`
- Job: `145542376203`
- Tested commit: `6b0114247a3a66f7fd6b602d0467204843ce0aed`
- Result: SUCCESS
- Unit tests: 49 passed
- The existing three-way fixture, validation baselines, candidate diagnostics, and candidate inventory gate also completed successfully.
- Final-heldout: `SEALED_NOT_EVALUATED`.

## Limits

This gate validates data structures and evidence lifecycle behavior. It does not test whether a learner autonomously discovers candidate expressions, chooses correct boundaries, learns lexical meaning, or transfers knowledge to unseen language. No semantic learning claim is made, and no NCA cognitive-core integration is performed.

## Decision

Keep this store as an experimental SEGMENTATION-03 layer. Next, define a learner-facing proposal contract that emits candidate hypotheses with occurrence coordinates and discovery evidence, then test it on train/validation only. Freeze the proposal and feedback protocol before any final-heldout evaluation.
