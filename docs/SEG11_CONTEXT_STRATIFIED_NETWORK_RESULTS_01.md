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

## Interpretation
A pooled edge whose endpoints belong to different contexts cannot occur in any one context-local projection. It is classified as NOT_PRESENT_IN_ANY_SINGLE_CONTEXT_VIEW, not as a disappeared relation. The local union must be a subset of the pooled graph; otherwise the runner raises an implementation error.
Context is a view partition, not a semantic label or truth criterion. No candidate merge, winner, segmentation path, or core proposer change is made.

## Claim boundary
This is an engineering projection test over synthetic authored records. It does not establish word boundaries, lexical identity, morphology, semantics, or natural-language performance. No external corpus was downloaded; P2 remains blocked.
