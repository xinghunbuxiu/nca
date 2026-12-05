# SEGMENTATION-03 Learner Process Boundary — Gate 01

Date: 2026-12-05  
Status: IMPLEMENTED / CI NOT YET VERIFIED  
Scope: public-input process contract only; no autonomous learner implemented.

## Implementation

- `nca/segmentation03_learner_process.py` builds a minimal JSON payload containing only schema version, public input digest, and sorted observation IDs/raw text.
- The learner runs as a separate subprocess. The runner does not pass evaluator gold, target spans, concept labels, split metadata, or feedback ledger state.
- Learner stdout must be one valid JSON proposal. The existing proposal validator checks its schema, input digest, candidate spans, evidence references, and bounds before any ingestion.
- Timeout, non-zero exit, invalid JSON, invalid proposal, and malformed command are rejected.
- `nca/segmentation03_learner_probe.py` is a protocol probe that emits a valid empty proposal. Empty output is a valid abstention, not a learning result.
- `tests/test_segmentation03_learner_process.py` covers payload allowlist, subprocess execution, empty proposal, invalid output, non-zero exit, timeout, and command validation.

## Security boundary

This is process/API isolation only, not an OS sandbox. The subprocess runs under the same operating-system user and may still access resources available to that user. Do not run untrusted hostile learner code on a machine containing secrets.

## Validation status

The files and workflow test registration have been committed. The GitHub Actions run for the final workflow-enabled commit has not yet been returned by the available run lookup, so this gate is **not marked PASS**. No test count is claimed here.

## Decision

Keep this as the learner-facing execution boundary. Next, implement a deliberately small candidate proposer that consumes only this public payload, then compare it against frozen baselines on train/validation. Keep final-heldout sealed until the proposer and protocol are frozen. Do not call the probe an autonomous learner.
