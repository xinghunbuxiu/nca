# NCA-2.0z-PROOF-PROVENANCE-06 — active evidence proof-ID projection

## Question

Can the isolated evidence lifecycle project active facts into the existing inference engine while preserving stable lifecycle record IDs in direct and derived proofs, including when FactMemory deduplicates identical facts?

## Scope

This is a narrow supporting prototype. It does not integrate EvidenceLifecycle into the production CognitiveCycle, change inference rules, or claim a new learning capability.

## Implementation

- Added `nca/evidence_projection.py`.
- The projection builds a FactMemory from ACTIVE EvidenceRecords only.
- It separately maps each exact Fact key to every active evidence record ID that produced it.
- Proof annotation copies proof objects and attaches `evidence_ids` to each proof fact.
- Annotation rejects proof facts that cannot be found in the active projection.

## Tests

Added `tests/test_evidence_projection.py` covering:
1. Stable evidence ID in a direct proof.
2. All record IDs retained when identical same-source observations are deduplicated by FactMemory.
3. Distinct source records remain separately visible in proof provenance.
4. Retracted evidence is absent from newly generated proofs.
5. Every fact in a two-hop derived proof maps to its record ID.
6. Proof annotation rejects a fact outside the active projection.

## Exact CI

- Test commit: `4c5be8213d93233600c7bd01758be4c37d3e6f11`.
- Push CI #47044278740: passed.
- PR CI #47044276726: passed.

## Result

The narrow provenance projection behaves as specified in the six covered cases. This demonstrates only that stable evidence IDs can be mapped onto current inference proofs without changing the inference engine. It does not prove complete lifecycle integration, re-inference after correction across all cases, snapshot-v2 correctness, broad language understanding, autonomous learning, or model-scale capability.

## Next gate

Extend the prototype with retraction/correction and snapshot/restore tests, then verify cross-reference integrity and v1 non-lossless migration behavior. Keep the existing CognitiveCycle implementation and schema v1 unchanged until the isolated experiment has sufficient evidence.


## Follow-up lifecycle and restore probe

Added five further tests in commit `d47daf1a2ec3ff3b290e61b7dde37767ad1c0803`:
- correction moves the proof to the replacement evidence ID and makes the old proposition UNKNOWN;
- snapshot/restore preserves the active proof ID after correction;
- retracted evidence remains absent after snapshot/restore;
- failed correction leaves the complete lifecycle snapshot unchanged;
- a stale proof containing a now-closed fact is rejected by the new active projection.

Exact-SHA Push CI #47045180534 and PR CI #47045173309 both passed. The original six projection tests plus these five follow-up tests passed in the full workflow.

This strengthens the isolated projection prototype but still does not integrate it into CognitiveCycle or validate a combined schema-v2 cognitive snapshot with cross-stream event references.
