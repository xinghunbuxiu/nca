# SEGMENTATION-03 Occurrence Decision Protocol — Gate 01

Date: 2026-12-05  
Status: IMPLEMENTED / CI PASSED  
Classification: explicit evidence-scoped decision protocol; not an autonomous learner.

## Implementation

- Added `nca/segmentation03_decision.py` with `OccurrenceDecisionEngine`.
- The engine queries one exact region in one observation and enumerates all overlapping candidate occurrences without collapsing them.
- Every candidate retains its own local evidence status: `SUPPORTED_HERE`, `REJECTED_HERE`, `CONFLICT`, `UNKNOWN`, or `UNREVIEWED`.
- Aggregate outcomes distinguish:
  - `UNKNOWN`: no local support and at least one unresolved alternative, or no candidates.
  - `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES`: one supported hypothesis but other overlapping candidates remain unresolved.
  - `SUPPORTED_LOCAL`: exactly one supported candidate and all overlapping alternatives explicitly rejected.
  - `MULTIPLE_SUPPORTED`: more than one overlapping candidate has local support.
  - `CONFLICT`: at least one overlapping candidate occurrence has contradictory feedback.
  - `NO_SUPPORTED_CANDIDATE`: all overlapping candidates are explicitly rejected; this is not a global negative lexical rule.
- Every result declares its scope as the current observation and overlapping spans only; global surface promotion is always false.
- Added tests for overlap retention, UNKNOWN, partial evidence, local support, multiple supported candidates, conflict, same-surface cross-context isolation, empty candidate regions, and invalid spans.

## CI

- Workflow run: [47493687713](https://github.com/xinghunbuxiu/nca/actions/runs/47493687713)
- Job: 145591879042
- Workflow-tested commit: `c4dea12598a39d85343ba41d2d1c45b370bd7285`
- Result: SUCCESS; all unit tests passed and the decision protocol runner completed. (The workflow log ends with `OK`; test runner summary is recorded in the Actions log.)

## Controlled experiment

For region `山海风` in `scene-a`, three overlapping hypotheses were preserved: `山海`, `山海风`, and `风铃`.

Observed decision sequence:

1. No feedback: `UNKNOWN` (3 unresolved candidates).
2. Only the long candidate supported: `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES` (does not force a winner).
3. Long candidate supported and both overlapping alternatives rejected: `SUPPORTED_LOCAL`.
4. Contradictory feedback on the long candidate: `CONFLICT`.
5. Same surface in a separate observation with no feedback: `UNKNOWN`; no evidence leaked across contexts.
6. A separate overlapping pair with both candidates supported: `MULTIPLE_SUPPORTED`.

No hidden gold labels or final-heldout data were used. Feedback was explicitly supplied synthetic feedback.

## Limits

This gate validates the decision semantics over explicit feedback, not the correctness of the feedback. The engine does not autonomously judge text, discover meaning, or learn a general lexical rule. It does not evaluate segmentation accuracy or semantic understanding. Final-heldout remains sealed.

## Decision

The next research step is not to add more deterministic status rules. We should now test whether feedback can be generated from a minimal interaction/learning task, where the system receives an observable contrast and has to ask or predict what distinguishes examples, then record the answer as evidence. Until then, the current system is a sound candidate/evidence bookkeeping substrate, not a cognitive learner.
