# Implementation 04 — Bounded learning action selection

Status: IMPLEMENTED as a deterministic selector over explicit structured declarations. Not autonomous tool discovery or semantic gap interpretation.

## What it does

- Receives diagnosed gaps and the evidence/artifact types still required for each gap.
- Receives candidate actions declaring which gaps they address, what artifact types they are expected to produce, cost, permissions, and a duplicate-detection fingerprint.
- Removes requirements already covered by existing artifacts.
- Rejects actions without required permissions.
- Greedily selects the action with the highest marginal priority-weighted requirement coverage per cost, recalculating after every selection.
- Stops at budget/action limits and reports uncovered requirements and reasons.

## Deliberate boundaries

- It does not decide what a gap means; a prior component or evaluator must declare required artifact types.
- It does not verify that an action really produces the declared artifact. Actual outputs must be ingested, checked for provenance and assessed separately.
- It does not hard-code a web/model/internal-search action taxonomy. Action identity is opaque; capabilities and permission requirements are declarations.
- It does not call tools, a model, or the network.
- The greedy score is a transparent baseline, not a claim of optimal information gain. Later experiments must compare it with fixed-order and human-selected policies.

## Failure semantics

Permission denial, insufficient budget, duplicate fingerprints, already-covered requirements, and unaddressable gaps remain explicit. An unselected action never counts as evidence, and an action plan never marks a learning gap as solved.

## Next validation

Run a matched-budget strategy comparison. Measure whether selected actions actually yield relevant, independent evidence and improve blind post-tests and transfer tests. If a cheaper action produces no useful evidence, its declared expected output must be revised based on observed outcomes rather than treated as success.
