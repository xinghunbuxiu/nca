# SEGMENTATION-11 Context-Stratified Network — Development Run 01

**Evidence class:** project-authored controlled fixture.

## Question

Does a relation in the pooled occurrence network also appear in a single-context projection, or does it exist only across context partitions?

## Method

- Build the pooled graph with the existing relation builder and unchanged predicates.
- Partition the same occurrence rows by exact context and build local projections.
- Compare signatures using relation type and endpoint occurrence IDs.
- Preserve raw occurrences and endpoint provenance.
- Report pooled-only cross-context relations separately; do not interpret local-view absence as disappearance.

## Actual CI result

The successful SEG-11 run produced 8 occurrence records, 11 pooled edges, and 3 context views. The union of within-context views contained 3 relation signatures; 8 additional pooled signatures were cross-context-only.

| Context | Occurrences | Local edges |
|---|---:|---:|
| conversation | 4 | 3 |
| document | 2 | 0 |
| meeting | 2 | 0 |

Pooled relation counts:

| Relation | Edges |
|---|---:|
| cross-observation shared subsequence | 3 |
| partial overlap | 1 |
| same-span competition | 1 |
| same-span same-surface | 1 |
| same-surface distinct observation | 5 |

The eight cross-context-only signatures consist of three shared-subsequence relations and five same-surface/distinct-observation relations. Every such record carries both endpoint contexts and the edge's observation, event, and source-node provenance.

## Interpretation

A pooled edge whose endpoints belong to different contexts cannot occur in any one context-local projection. It is classified as NOT_PRESENT_IN_ANY_SINGLE_CONTEXT_VIEW, not as a disappeared relation. The local union is a subset of the pooled graph; the run reports zero local-only signatures.

Context is a view partition, not a semantic label or truth criterion. No candidate merge, winner, segmentation path, or core proposer change is made.

## Claim boundary

This is an engineering projection test over synthetic authored records. It does not establish word boundaries, lexical identity, morphology, semantics, or natural-language performance. No external corpus was downloaded; P2 remains blocked.
