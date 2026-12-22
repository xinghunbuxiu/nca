# SEG-11 Structural Lineage Generations — Design 01

## Purpose
Extend adjacent-snapshot structural comparisons into a multi-generation directed acyclic hypothesis graph. The graph describes possible ancestry through candidate overlap; it does not certify causal inheritance.

## Node and edge rules
- Each occurrence-level connected triad remains a distinct motif node.
- A directed edge is retained from every source motif to every next-snapshot target motif with a non-empty candidate identity intersection.
- All overlapping alternatives remain; there is no best successor, winner, or one-to-one matching.
- Disjoint candidate sets do not create ancestry edges, even when their layout resembles a replacement.
- A node without an incoming overlap edge is a new/unlinked lineage seed.

## Multi-generation propagation
For each node, dynamic programming propagates:
- all possible ancestor motif IDs;
- all possible seed motif IDs;
- minimum and maximum generation depth;
- candidate-overlap path count, summing all predecessor path counts at merges.

Path count is a count of structural routes, not independent evidence.

## Independent evidence
The event-lineage DAG is audited separately. Motif nodes report root event IDs, root source IDs, and unresolved events from their occurrence provenance. Multiple motif paths that inherit one root event still count as one independent root. Missing parent references remain unresolved, never promoted to roots.

## Interpretation limits
Split, merge, ancestry and path counts are descriptive candidate-overlap hypotheses only. They do not prove causal descent, word identity, linguistic boundaries, or semantic correctness. Fixtures are project-authored controlled data. Natural-corpus P2 remains blocked.
