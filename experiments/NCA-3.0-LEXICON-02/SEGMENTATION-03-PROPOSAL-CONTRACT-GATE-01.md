# SEGMENTATION-03 Learner Proposal Contract — Gate 01

Date: 2026-12-05  
Status: PASS — contract validation only

## Purpose

Define the learner-facing output protocol for proposing candidate expression hypotheses. The learner is responsible for proposing; the contract validates structure, source provenance, and input binding. The contract does not infer, rank, or certify linguistic correctness.

## Contract

Module: `nca/segmentation03_proposal.py`

Public input is a mapping of opaque observation IDs to raw text. A canonical SHA-256 digest binds the proposal to the exact public corpus independent of mapping insertion order.

A proposal contains only:
- schema version, learner ID, run ID, and public input digest;
- candidate IDs and raw surfaces;
- exact occurrence coordinates into public observations;
- evidence records with opaque IDs, a bounded evidence kind, and exact source coordinates.

The validator rejects unknown fields, stale input digests, unknown observation IDs, out-of-range spans, candidate surfaces that do not equal the referenced source substring, duplicate candidate/evidence IDs, duplicate occurrence coordinates, unsupported evidence kinds, and missing/duplicate evidence references.

Overlapping or nested spans are allowed when they are distinct exact occurrences. A candidate may have multiple occurrences, but one occurrence coordinate cannot be duplicated under another candidate ID. An empty candidate list with an empty evidence list is a valid abstention; it is not treated as a successful discovery.

Validated proposals can be ingested into `CandidateHypothesisStore`, preserving the existing occurrence-scoped feedback behavior.

## Validation

- Workflow: `47483316912`
- Job: `145559076001`
- Exact tested commit: `e9a57f8c5412ff247384dc88155b0a66d17e507a`
- Result: SUCCESS
- Unit tests: 60 passed, including 11 new proposal-contract tests.
- Existing three-way fixture, validation baselines, diagnostics, and candidate inventory gate completed successfully.
- Final-heldout remains `SEALED_NOT_EVALUATED`.

## Important limits

This validates a protocol and a deterministic validator only. No actual learner is connected to the contract yet. It does not prove autonomous candidate generation, segmentation, lexical grounding, meaning formation, or semantic transfer. A structurally valid proposal may still be linguistically wrong.

The proposal's evidence records are provenance pointers into public input, not independently verified proof. The process boundary is not an OS sandbox.

## Decision

Freeze this as Proposal Contract v1 for the next integration stage. Next, build a learner process adapter that sends only training observations, receives one JSON proposal, validates it against the exact input digest, and ingests it into the hypothesis store. Start with a no-learning probe to test the process boundary; do not mislabel the probe as a learner. Then implement candidate generation separately and compare it against frozen validation baselines. Do not open final-heldout before the learner and parameters are frozen.
