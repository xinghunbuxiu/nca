# SEG-11 Branch/Merge Event-Lineage Factorial — Results 01

## Execution
- Commit: `7624c5855dda7a6ae45a721e567af7507fdbd000`
- Workflow: SEGMENTATION-11 Sequence Dependence
- Run: `51013325746`
- Artifact: `seg11-sequence-dependence-p1` (`17526858353`)
- Companion CI: NCA CI `51013325660`; JCS Golden Vectors `51013325722`
- All three workflows completed successfully.

## Artifact-verified results

All four variants retained the fixed structural topology: 13 candidate-overlap edges and 8 final structural paths.

| Variant | Independent root events | Unresolved events | Final root IDs | Final unresolved IDs | Invariants |
|---|---:|---:|---|---|---|
| baseline | 1 | 0 | event-A0 | — | PASS |
| independent_branch | 2 | 0 | event-A0, event-B3-independent | — | PASS |
| derived_branch | 1 | 0 | event-A0 | — | PASS |
| unresolved_branch | 1 | 5 | event-A0 | event-E0 | PASS |

The unresolved count is the propagated unresolved-event accounting reported by the artifact; the final unresolved ID set contains `event-E0`.

## Interpretation
- Changing event independence changes the independent-root count without changing structural topology.
- A derived event does not create an additional independent root.
- A missing parent is not silently promoted to a new root; unresolved lineage remains explicit.
- Structural path multiplicity is not an independent-evidence count.

## Claim boundary
This is a project-authored controlled fixture. It validates event-lineage bookkeeping and invariants only. It does not validate natural-language segmentation, linguistic boundaries, semantic correctness, adjudicator quality, or P2. Natural-corpus evaluation remains BLOCKED pending corpus rights, normalization, leakage, and annotation-boundary review.
