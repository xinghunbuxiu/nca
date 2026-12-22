# SEG-11 Structural Branch Lineage — Design 01

## Objective
Describe structural transitions between three-candidate overlap motifs across adjacent global timestamp snapshots without asserting branch identity or selecting a successor.

## Comparison protocol
- Generate all connected triad motif instances independently in each timestamp snapshot.
- Compare every source motif with every target motif in the next globally observed timestamp.
- Retain the full Cartesian product; no greedy, one-to-one, or best-successor assignment.
- Candidate similarity is descriptive set intersection, union, and Jaccard only. No threshold or composite score.
- Geometry is exact candidate-relative start offset and span length keyed by candidate ID.
- Edge topology is exact indexed relation type and direction.

## Pairwise classifications
1. EXACT_STRUCTURAL_RECURRENCE: same candidate set, geometry, and edge topology.
2. GEOMETRY_ONLY_CHANGE: same candidates but changed geometry.
3. EDGE_TOPOLOGY_CHANGE: same candidates and geometry but changed edge topology.
4. GEOMETRY_AND_EDGE_TOPOLOGY_CHANGE: both dimensions changed.
5. PARTIAL_CANDIDATE_OVERLAP: non-empty but unequal candidate sets.
6. CANDIDATE_REPLACEMENT: disjoint candidate sets with identical geometry and edge topology.
7. UNRELATED_OR_NEW_STRUCTURE: remaining disjoint structures.

## Split and merge hypotheses
The bipartite overlap graph uses non-empty candidate intersection as an edge. A source motif with more than one target neighbor participates in a split; a target with more than one source neighbor participates in a merge. These are graph-degree descriptions, not confirmed causal inheritance. All pairwise hypotheses remain visible.

## Temporal and provenance rules
Only adjacent globally observed timestamps are compared. A structure absent from a snapshot is not treated as deleted. Every hypothesis retains source/target motif IDs, observation IDs, contexts, timestamps, candidate sets, geometry, edges, and endpoint provenance.

## Claim boundary
Structural transition audit only. It does not establish true branch identity, wordhood, semantic validity, or segmentation correctness. Authored fixtures validate mechanics only; natural-corpus P2 remains blocked.
