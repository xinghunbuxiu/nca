# SEG-11 Multilayer Structure Network — Design 01

## Objective

Connect the previously separate candidate, occurrence, pairwise relation, three-candidate motif, and event-lineage views without collapsing their identities or evidence.

## Node layers

1. Candidate identity.
2. Exact occurrence with source, event, observation, context, timestamp, surface, and span.
3. Pairwise relation instance, retaining relation type, direction, evidence, and both endpoints.
4. Three-candidate motif instance, retaining all three occurrence members and motif topology.
5. Event identity, retaining parent IDs, resolved root IDs, and lineage status.

## Cross-layer edges

- Candidate → occurrence: which candidate identity is instantiated by an occurrence.
- Occurrence → event: event provenance.
- Occurrence ↔ relation instance: exact pairwise relation endpoints.
- Occurrence → motif instance: membership in a specific observed triad.
- Parent event → derived event: lineage edge, including dangling references for missing parents.

## Invariants

No occurrence, relation, motif instance, or event is deduplicated by this projection. A repeated event ID is one event; a derived event does not create a new independent root. Missing parents remain visible. No candidate score, winner, segmentation path, or semantic interpretation is produced.

## Claim boundary

This is a structural data projection over controlled authored fixtures or explicitly supplied occurrences. It is not evidence of natural-language wordhood, semantic validity, or correct segmentation. P2 remains blocked.
