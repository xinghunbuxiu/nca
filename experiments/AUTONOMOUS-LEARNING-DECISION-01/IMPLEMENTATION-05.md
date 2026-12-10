# Implementation 05 — Learning action outcome review

Status: IMPLEMENTED as a deterministic comparison of declared expectations and recorded action outcomes. It is not an autonomous root-cause classifier.

## Purpose

The action selector currently produces a plan, but a selected action must not be treated as successful merely because it was selected or executed. This stage compares the plan with the recorded result before NCA decides what to do next.

## Contract

- Planned action: stable action ID, expected artifact types, planned cost.
- Observed action: matching action ID, execution status, actual artifact types, evidence references, actual cost, and an explicit usefulness assessment.
- A usefulness assessment must identify its reviewer and rationale. An unassessed result remains unassessed.
- Review findings preserve execution failure/partial completion, missing or unexpected outputs, cost overruns, and usefulness status.
- The next-step signal is one of REPLAN, HOLD_FOR_REVIEW, or ASSESS_EVIDENCE.

## Safety and epistemic boundaries

- Artifact presence is not proof of relevance, truth, source independence, or learning.
- USEFUL is an explicit external assessment, not something this module infers.
- This module does not infer whether the original gap, question, action, source, interpretation, integration, or test was the root cause. That requires a separately evidenced adjudication stage.
- No action outcome, including a useful one, marks a learning gap solved. Evidence must still pass provenance, claim assessment, and learner evaluation.
- No strategy policy is automatically changed from a single result. Failed attempts and their evidence remain available for later comparison.

## Validation

The unit tests cover successful outputs, partial results, missing outputs, unexpected outputs, execution failure, cost overrun, unassessed usefulness, reviewer evidence requirements, and action identity mismatch.
