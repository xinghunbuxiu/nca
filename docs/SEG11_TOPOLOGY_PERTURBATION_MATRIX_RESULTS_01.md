# SEGMENTATION-11 Topology Perturbation Matrix — Development Run 01

**Evidence class:** project-authored controlled factorial fixture.

## Design

A full 2×2×2×2 factorial matrix varies four factors independently: observation content (base/expanded), candidate inventory (full/restricted), event lineage (shared root/independent roots), and context (unchanged/changed). It contains 16 cases, 32 one-factor contrasts, and 24 pairwise interaction checks. Every contrast changes exactly one factor while holding the other three constant.

## Measurement separation

- **Topology:** relation signatures from the existing non-adjudicating occurrence graph.
- **Evidence:** independent root event count for repeated candidate cand-cloud, resolved by the existing lineage-DAG accounting.
- **Coverage:** raw occurrences excluded by a restricted inventory remain in raw provenance.
- **Context:** context values remain attached to each occurrence but are not relation predicates.

No aggregate score or winner is calculated.

## Pairwise interaction analysis

For each pair of factors, the effect of one factor is compared at both levels of the other factor, while the remaining two factors are held constant. Effects are compared as exact relation additions/removals, topology-change flags, and independent-root-count deltas—not as a scalar score.

The authored fixture is designed to expose an observation-content × candidate-inventory interaction: the expanded occurrence changes topology when inventory is full, but not when inventory is restricted. The other factor pairs serve as negative controls in this fixture. A detected interaction is a property of this controlled setup, not a general claim about natural language.

## Independent evidence decomposition

The audit now reports two distinct quantities for the repeated candidate: unique root event count and independent source-node count. In this fixture, shared-root lineage yields one root event and one root source node; independent-root lineage yields two root events and two root source nodes. Ambiguous root-source identities are surfaced separately rather than counted as additional source diversity.

These values are computed from the existing lineage DAG, not from raw occurrence count. A copied or derived observation therefore does not automatically become an independent witness.

## Controlled effects

- Content expansion introduces cand-bay. It alters topology when inventory is full and is invisible to the restricted inventory view; pairwise interaction checks isolate this dependency.
- Inventory restriction suppresses relations involving excluded candidates but does not erase raw records.
- Switching evt-cloud-2 from a child of evt-cloud-1 to an independent root changes independent evidence count from one to two without changing graph topology.
- Changing context from scene-alpha to scene-beta changes provenance only under the current graph predicate.

## Interpretation boundary

This isolates engineering-level factor effects on authored fixtures. It does not demonstrate natural-language segmentation, word boundaries, morphology, semantics, or linguistic validity. Absence from a restricted view is not proof of structural disappearance. No external natural-language corpus was downloaded; P2 remains blocked.
