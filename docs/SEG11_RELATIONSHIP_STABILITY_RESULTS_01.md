# SEGMENTATION-11 Relationship Stability — Results 01

## Evidence boundary

This is an engineering audit on the existing 12-node, 17-edge, seven-event project-authored fixture. It is not a natural-language evaluation and does not establish segmentation accuracy, wordhood, morphology, semantic understanding, or P2 qualification. No external corpus was downloaded.

## Baseline

- Occurrence nodes: 12
- Relation edges: 17
- Connected components: 3
- Unique observations: 7
- Unique event IDs: 7
- Unique source-node IDs: 7

## Perturbation results

| Perturbation | Edge count | Added edges | Removed edges | Unique event IDs | Edge set invariant |
|---|---:|---:|---:|---:|---:|
| Input-order permutation | 17 | 0 | 0 | 7 → 7 | Yes |
| Context-only change | 17 | 0 | 0 | 7 → 7 | Yes |
| Duplicate record with same event ID | 20 | 3 | 0 | 7 → 7 | No |
| Add candidate to existing inventory | 24 | 7 | 0 | 7 → 7 | No |

## Findings

### 1. Input-order invariance is now enforced

Occurrence nodes are sorted by stable occurrence ID before pairwise relation construction, and edges are sorted by relation/source/target. Partial-overlap edges use spatial ordering (left-to-right) rather than input order. Reversing the fixture input produces the same edge set.

### 2. Context is provenance, not yet a relation predicate

Changing every context field leaves the edge set unchanged. The changed context remains in occurrence provenance. This is intentional at this stage: context-sensitive relation inference has not been implemented and must not be implied by the current graph.

### 3. Duplicate records must not become independent evidence

Adding a copied occurrence with an existing event ID increases occurrence count from 12 to 13 and edge count from 17 to 20, while unique event IDs remain 7. The graph correctly preserves the copied record as an occurrence, but its additional edges show why edge count or occurrence count cannot be interpreted as independent evidence volume.

This result motivates a separate evidence-accounting layer keyed by event lineage and source identity. The graph itself must preserve records; evidence accounting must avoid counting copies as independent events.

### 4. Candidate inventory changes graph topology

Adding one rival candidate creates seven additional relation edges (17 → 24) without adding a new event. The relation graph is therefore conditional on the current candidate inventory. Downstream analysis must record the inventory version and must not compare raw edge counts across inventories as if they were directly comparable.

## Implementation and verification

- Graph output is deterministic under input-order permutation.
- Partial-overlap edge direction is canonicalized by spatial order.
- Five new stability tests cover order invariance, context-only changes, duplicate-event handling, candidate-inventory sensitivity, and input immutability.
- The latest SEG-11 Sequence Dependence workflow passed and uploaded both JSON and Markdown stability artifacts.
- No winner, composite score, or segmentation path is produced.

## Next step

Separate the graph from evidence accounting. Preserve every occurrence and its provenance, but calculate independent support by event lineage, source identity, and copy/derivation relationships. Then test whether relation support survives the removal of duplicate or derived records. Do not deduplicate the archive itself; only prevent copied records from inflating independent support.
