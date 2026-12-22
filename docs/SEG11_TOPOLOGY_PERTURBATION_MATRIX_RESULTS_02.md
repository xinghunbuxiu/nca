# SEGMENTATION-11 Topology Perturbation Matrix — Development Run 02

**Evidence class:** project-authored controlled factorial fixture.

## Design expansion

Version 02 extends the 2×2×2×2 matrix to a 2×2×2×2×2 factorial design. It separates five factors:

1. Observation content: base / expanded.
2. Candidate inventory: full / restricted.
3. Event lineage: shared root / independent roots.
4. Context: unchanged / changed.
5. Root-source diversity: same source node / distinct source nodes.

The expanded design contains 32 cases, 80 one-factor contrasts, and 80 pairwise interaction checks. Each one-factor contrast changes one factor while holding the other four constant. Each pairwise interaction check compares the effect of one factor at both levels of another while holding the remaining three constant.

## Why root events and source nodes are separate

An independent root event is not automatically an independent source. Two root events may be separately collected but originate from the same source node. Conversely, a derived event recorded by another source node remains derived from its parent root and does not become an independent root merely because its recorder differs.

The audit therefore reports separately:

- unique root-event count;
- unique source-node count among unambiguous root events;
- ambiguous root-source identities;
- unresolved lineage events.

No composite independence score is formed.

## Controlled interactions

Two interactions are intentionally represented:

- Observation content × candidate inventory: a new candidate occurrence affects topology only when the inventory includes it.
- Event lineage × root-source diversity: changing an event from derived to independent creates another root event, but adds a second root source only when the new root is assigned a distinct source node.

The other factor pairs are negative controls in this authored fixture. These are fixture-specific outcomes, not universal laws.

## Interpretation boundary

The experiment audits engineering-level effects on controlled records and existing relation/evidence functions. It does not establish natural-language segmentation, word boundaries, morphology, semantics, or linguistic validity. Context is retained as provenance but is not currently a relation predicate. Excluded occurrences remain in the raw record set. No external natural-language corpus was downloaded; P2 remains blocked.
