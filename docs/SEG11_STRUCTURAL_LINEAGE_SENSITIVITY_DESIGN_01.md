# SEG-11 Structural Lineage Sensitivity — Design 01

## Question
Which parts of a multi-generation candidate-overlap lineage graph change under controlled changes to observations, event ancestry, and context labels, and which evidence counts must remain invariant?

## Predeclared perturbations
1. **Same-event replay:** add a later observation with new occurrence/observation IDs but the same event and source IDs. It may add structural nodes/routes; it must not add an independent root event.
2. **Independent event/new source:** add a later observation with identical candidate geometry but a new root event and source. Root-event and root-source counts each increase.
3. **Independent event/same source:** add a distinct root event that reuses the existing source identity. Root-event count increases; root-source count does not.
4. **Same event/second source:** retain one event ID but add a second source identity. Root-event count remains stable; source identity becomes ambiguous rather than being silently counted as two independent roots.
5. **Derived event:** add a new event explicitly derived from the existing root. Event count increases, but independent root-event and root-source counts do not.
6. **Context stratification:** change only the latest snapshot's context label. This must not create an event root. Context is retained as provenance, not treated as an event.
7. **Unrelated candidate motif:** add a disjoint G/H/I motif. It must be retained as an unlinked seed, not connected by layout resemblance.
8. **Occurrence ablation:** remove one candidate's occurrence from the latest snapshot. The missing motif is not replaced by an invented node or interpreted as deletion.
3. **Context stratification:** change only the latest snapshot's context label. This must not create an event root. Context is retained as provenance, not treated as an event.
4. **Unrelated candidate motif:** add a disjoint G/H/I motif. It must be retained as an unlinked seed, not connected by layout resemblance.
5. **Occurrence ablation:** remove one candidate's occurrence from the latest snapshot. The missing motif is not replaced by an invented node or interpreted as deletion.

## Explicit boundary
The current motif generator consumes observed occurrences, not an external candidate catalog. Adding an unused catalog entry cannot create a motif; this is an input-boundary fact, not an experiment on catalog coverage. Occurrence ablation is not equivalent to proving a candidate does not exist.

## Metrics
Per scenario: snapshot count, motif nodes, overlap edges, unique events, independent root events, independent root sources, ambiguous root-source identities, derived events, unresolved events, and total per-node route counts. Route counts are never added to evidence counts.

## Claim boundary
All inputs are project-authored controlled fixtures. This matrix tests implementation invariants and sensitivity semantics only. It does not establish natural-language segmentation accuracy, semantic validity, or P2 readiness.
