# SEGMENTATION-11 Context + Temporal + Lineage Audit — Run 01

**Evidence class:** project-authored controlled fixture.

## Research question
Can relation topology over time, context-specific visibility, and independent evidence lineage be audited together without collapsing their distinct meanings?

## Method
- Reuse the existing relationship-evolution audit for time-ordered relation signatures.
- Build context-local projections separately inside each observation snapshot.
- Track the context set attached to each recurring relation signature.
- Reuse the event-lineage DAG accountant; preserve all occurrence rows and count unique root events rather than occurrences or edges.
- Keep source-node diversity separate from independent root-event count.

## Interpretation
Time recurrence, context migration, and evidence independence are distinct dimensions. A repeated event ID remains one event across observations. A derived event does not add an independent root. A new source node attached to an existing event is not independent support; if one root event has conflicting source identities, the accountant marks that root as ambiguous rather than inflating source diversity.
Context-local absence is not proof of disappearance. A context-set change is only a change in observed provenance, not semantic identity or equivalence. Exact candidate IDs and surfaces remain unchanged; no merge, winner, or segmentation path is selected.

## Claim boundary
This is an engineering audit over synthetic authored records. It does not establish lexical identity, word boundaries, morphology, semantics, or natural-language performance. No external corpus was downloaded; P2 remains blocked.
