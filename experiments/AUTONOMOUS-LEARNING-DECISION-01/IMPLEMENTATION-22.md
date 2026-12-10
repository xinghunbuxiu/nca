# IMPLEMENTATION-22 — Resume provider result projection without replay

## Problem

A provider may have durably completed and archived its response, while the
controller-side cost projection or artifact extraction fails. Re-running the
action executor must not invoke the external provider again.

## Changes

- The provider action executor inspects the durable lifecycle before invocation.
- A persisted SUCCEEDED or FAILED receipt is reconstructed and validated against
  the deterministic request rebuilt for the selected action.
- A completed provider operation is never invoked again during projection retry.
- A RESERVED or UNKNOWN budget reservation can be settled from the validated
  durable terminal receipt; an already SETTLED reservation remains immutable.
- Unresolved lifecycle states raise ProviderOutcomeUnknown and require external
  reconciliation; they are never replayed.
- Added regression tests for cost-projection and artifact-extraction failures.

## Limits

This remains a single-writer local ledger design. The request builder must
reconstruct the same operation/request identity. The extractor and cost
projector must be deterministic or independently versioned by the caller.
This does not persist controller projection output itself, provide distributed
locking, or make the whole decision cycle transactional. Evidence still
requires independent review.
