# SEG-11 Structural Lineage Sensitivity — Results 01

Evidence class: project-authored controlled fixture.

The initial six-case audit was extended to nine scenarios to separate root-event identity from root-source identity and derived-event ancestry.

Predeclared distinctions:
- Replaying the same event from the same source can add structural paths without adding a root.
- A new root event from a new source adds one root event and one root source.
- A new root event reusing an existing source adds one root event but no new root source.
- A single event observed from multiple source IDs remains one root event and is marked source-identity ambiguous.
- A derived event adds an event record but inherits its parent's root and does not create a new independent root.
- A disjoint motif is added alone, with no cloned copy of the baseline motif, so its event-root delta is exactly one.
- Context relabeling and occurrence ablation retain their original interpretations.

The machine-readable artifact records all scenario summaries and invariants. Controlled fixtures only; no natural-language segmentation validity is claimed. P2 remains blocked.
