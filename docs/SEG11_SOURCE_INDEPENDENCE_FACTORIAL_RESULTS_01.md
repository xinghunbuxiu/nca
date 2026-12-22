# SEG-11 Source-Independence Factorial — Results 01

## Execution provenance
- Commit under test: `e064e8249447f2dd5fac04896abb4c3c422411d1`
- Workflow: SEGMENTATION-11 Sequence Dependence
- Run: `51027419241` — SUCCESS
- Artifact: `seg11-sequence-dependence-p1` (`17533912546`)
- NCA CI: run `51027419314` was still in progress when this report was written.
- JCS Golden Vectors: run `51027419281` — SUCCESS.

## Artifact-verified factorial

| Scenario | Independent roots | Root sources | Observed sources | Derived sources | Source-identity exceptions |
|---|---:|---:|---:|---:|---:|
| independent_events_different_sources | 2 | 2 | 2 | 0 | 0 |
| independent_events_same_source | 2 | 1 | 1 | 0 | 0 |
| same_root_multiple_sources | 1 | 0 | 2 | 0 | 1 |
| derived_event_new_source | 1 | 1 | 2 | 1 | 0 |
| missing_root_source | 1 | 0 | 0 | 0 | 1 |

All five scenarios passed their expected tuple checks. The artifact contains both machine-readable JSON and a Markdown summary.

## Interpretation

1. Event independence and source independence are separate dimensions. Two independent root events can share one source node.
2. Multiple source IDs attached to one root event do not create multiple independent roots; the root's source identity is marked ambiguous.
3. A derived event's own source remains visible in observed provenance, but it is not promoted to an independent root source.
4. A missing source ID remains unresolved and contributes no known source identity; it does not erase the root event itself.

## Claim boundary

This is a project-authored controlled fixture. It validates source/event accounting invariants only. It does not establish independent human witnesses, natural-language segmentation, lexical boundaries, semantic correctness, or adjudicator quality. P2 natural-corpus evaluation remains BLOCKED.
