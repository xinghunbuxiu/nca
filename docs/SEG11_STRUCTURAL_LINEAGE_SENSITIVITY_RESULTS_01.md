# SEG-11 Structural Lineage Sensitivity — Results 01

Evidence class: project-authored controlled fixture.

The runner emits six scenario summaries and explicit contrasts for same-event replay, independent event insertion, context-label change, disjoint motif insertion, and occurrence ablation.

Interpretation rules:
- A replay can add a snapshot and structural routes without adding a root event.
- A genuinely new event/source root increases independent evidence accounting without changing the candidate-overlap rule.
- Context labels remain provenance; changing a label does not create an event.
- Disjoint candidate motifs remain visible as unlinked seeds.
- Removing an occurrence can remove a motif; absence is not interpreted as semantic deletion.

The JSON artifact is the machine-readable result and records every invariant. All scenarios are controlled fixtures, not natural-language validation. P2 remains blocked.
