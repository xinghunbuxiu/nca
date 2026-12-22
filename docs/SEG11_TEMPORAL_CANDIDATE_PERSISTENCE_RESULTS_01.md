# SEGMENTATION-11 Temporal Candidate Persistence — Results 01

## Scope
Audit candidate recurrence across observations and time while preserving candidate identity, exact surface, event lineage, source identity, timestamp, and context as separate dimensions. The experiment does not change the proposer or alignment enumerator and does not infer semantic equivalence or preferred segmentation.

## Protocol
- Group by candidate identity and exact surface, never by surface alone.
- Preserve every occurrence and provenance field.
- Require ISO-8601 timestamps with explicit timezone offsets.
- Resolve independent support through the existing multi-parent event-lineage DAG.
- Count each root event once, including diamond-shaped lineage.
- Keep missing lineage branches unresolved.
- Retain context values without interpreting context changes as meaning changes.
- Keep surface variants and candidate identities separate; no automatic merging or winner.

## Controlled fixture coverage
Same surface repeated from one root; copied record sharing an event ID; separate root from another source; a multi-parent derived event joining two roots; surface variant under one candidate identity; competing candidate surface; and missing parent lineage.

## Interpretation boundary
This verifies bookkeeping invariants only: chronology, exact-surface grouping, candidate identity separation, lineage-aware support, and provenance preservation. It cannot establish semantic identity, morphology, linguistic validity, or correct segmentation.

**Evidence class:** project-authored controlled fixture only. No natural-language corpus downloaded. P2 remains blocked pending corpus and annotation-rights review.
