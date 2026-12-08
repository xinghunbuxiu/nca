# NCA Brain Cognitive State Controller v0.1

## Purpose

The Brain controller is the cognitive control loop boundary. This module
implements only explicit state transitions and bounded execution-cycle
accounting. It does not implement an LLM, a hypothesis generator, a reasoning
algorithm, a domain ontology, or automatic evidence assessment.

## States

`CREATED -> OBSERVING -> HYPOTHESIZING -> PLANNING -> EXECUTING -> EVALUATING`

From EVALUATING, the policy may choose LEARNING, REVISING, NEEDS_INPUT,
COMPLETED, or FAILED. LEARNING may return to OBSERVING for another bounded
cycle, while REVISING may return to HYPOTHESIZING or PLANNING. NEEDS_INPUT may
resume at OBSERVING or HYPOTHESIZING. COMPLETED and FAILED are terminal.

The state machine rejects all undeclared transitions. Each transition records
revision, prior/next state, reason, evidence references, optional decision
reference, cycle count, and timestamp.

## Evidence and policy boundary

The state controller does not decide whether a claim is true. The caller
supplies the transition decision and its reason/evidence references. Model
outputs remain proposals until a separate evaluator or human review policy
accepts them. Evidence references point to immutable artifacts; source text is
not copied into the transition history.

## Event recording

An optional event sink may implement the append interface of
`AppendOnlyLearningLedger`. The controller appends the transition event
before mutating in-memory state. If append fails, the state and revision remain
unchanged. The JSONL ledger adapter is currently single-writer and local; this
does not provide distributed CAS or multi-worker session ownership.

## Limits

- `max_cycles` bounds the number of EXECUTING phases in one session.
- `expected_revision` rejects stale in-process callers but is not a distributed
  compare-and-swap primitive.
- No automatic state persistence/recovery, policy engine, hypothesis model,
  evidence independence analysis, parallel branches, retry scheduler, or
  remote coordinator is implemented.
- The state machine is intentionally content-agnostic: users can supply new
  articles or other materials without adding domain-specific knowledge to code.

This controller establishes the control-flow skeleton for future learning and
reasoning capabilities; it is not a complete cognitive model.
