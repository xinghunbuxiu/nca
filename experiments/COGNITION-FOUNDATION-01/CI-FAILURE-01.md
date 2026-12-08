# COGNITION-FOUNDATION-01 — CI failure record 01

Date: 2026-12-04

## Trigger

Full-repository PR workflow run **47285306367**, exact HEAD `282c876ede4f1cbf8031e18457019e059df4a474`, completed with failure. The dedicated lexical workflow passed; this failure was in the full repository suite.

## Failure

`tests/test_cognition.py::test_duplicate_representation_is_idempotent_but_conflict_rejected`

The test first inserted representation ID `rep-1`, then submitted a different value (`Cat`) with the same ID and original span. The implementation validated the changed candidate's source span before checking whether the ID already existed. It therefore raised `representation value does not match source span`, while the test expected the more fundamental append-only identity conflict (`representation_id already exists`).

Full suite result: 527 tests executed; 1 failure.

## Diagnosis

The insertion contract is identity-first after confirming the referenced observation exists:

1. An identical existing representation ID and payload is an idempotent no-op.
2. An existing representation ID with any different payload is a conflict and must be rejected as such.
3. Only a previously unseen ID proceeds to full candidate/span/status validation.

This preserves strict validation for new records and deterministic append-only identity semantics.

## Status

Failure is retained as a permanent experiment record. A subsequent fix is recorded in a new commit; this file is not overwritten. This failure does not indicate semantic cognition failure; it exposed an ordering defect in the record-store contract.
