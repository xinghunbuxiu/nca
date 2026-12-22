# SEG-11 Branch/Merge Event-Lineage Factorial — Design 01

## Question
With the candidate-overlap motif topology held fixed, do independent, derived, and unresolved event lineages change evidence accounting without changing structural path multiplicity?

## Controlled variants
The same six-snapshot topology is reused in four variants:
1. baseline: all branches ultimately descend from event-A0;
2. independent_branch: B3 becomes a new event with a new source and no parent;
3. derived_branch: B3 becomes a new event derived from event-A0;
4. unresolved_branch: B3 declares a missing parent, which must remain unresolved.

C0 is updated to reference the corresponding B3 event ID. Candidate IDs, motif instances, and candidate-overlap relationships remain unchanged.

## Expected behavior
- Every variant retains 13 candidate-overlap edges and 8 final structural paths.
- Only the independent branch variant adds a second independent root.
- The derived branch variant remains at one root.
- The unresolved branch variant does not invent a root and propagates unresolved lineage.
- Structural invariants remain true in every variant.

## Scope
This isolates event provenance accounting from structural topology. It is a controlled software fixture, not natural-language evidence, segmentation truth, or P2 evaluation.
