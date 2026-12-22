# SEG-11 Lineage Edge Adjudication — Results 03

**Evidence class:** project-authored controlled fixtures only.

This batch extends the prior lineage stress suite with occurrence-level provenance preservation.

| Adversarial condition | Required behavior |
|---|---|
| Known root plus missing parent | Keep the known root; mark the derived event partially unresolved |
| Conflicting parent declarations | Preserve conflict status and propagate unresolved state to descendants |
| Known root merged with a cycle | Retain the known root without resolving the cyclic branch |
| Disjoint cycle components | Count cycle members independently; do not contaminate a valid unrelated root |
| Replayed occurrences | Preserve every occurrence and its timestamp/context/span; do not inflate root-event count |
| Missing source on one occurrence | Preserve known source IDs but mark event source identity partially unresolved |
| Cycle source provenance | Preserve observed sources without promoting them to independent root sources |

The executable runner emits eight Boolean invariants in `experiments/results/seg11_lineage_edge_adjudication_01.json`. Unit tests separately assert occurrence timestamps, context, exact character spans, missing-source occurrence IDs, and cycle provenance.

**Claim boundary:** these fixtures validate lineage accounting and archival invariants only. They do not establish natural-language correctness, segmentation accuracy, or P2 performance. Natural-corpus evaluation remains blocked pending corpus licensing, normalization, leakage, and annotation-boundary review.
