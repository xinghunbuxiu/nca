# SEGMENTATION-04 Fixture Review Correction 01

Date: 2026-12-05
Status: corrected; exact-HEAD CI verification pending at time of archive

## Finding

A manual review found that the first draft of the incomplete-inventory case registered candidate spans `[0,2)`, `[3,5)`, **and `[0,5)`**. The full-span candidate made a complete tiling possible, contradicting the scenario label and the test's intended claim.

This was a fixture-construction defect, not a learner result. The earlier 137-test pass validated the original fixture code but did not prove the intended missing-candidate condition.

## Correction

- Removed the misleading full-span candidate `[0,5)`.
- Kept only `[0,2)` and `[3,5)`.
- Added an explicit test that no registered candidate covers character index 2 (`丙`), so the current inventory cannot tile the entire observation.
- Kept the hidden evaluator's expected inventory completeness as false.
- No final-heldout material was accessed.

## Why preserve this record

A green test suite cannot compensate for a wrongly constructed experiment. The original result remains part of the history; this correction records the defect and the exact repair rather than rewriting the earlier record.
