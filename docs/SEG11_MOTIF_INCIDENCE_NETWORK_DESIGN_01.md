# SEG-11 Motif Incidence Network — Design 01

## Research question

Does a candidate occurrence identity participate in multiple connected three-candidate motifs, creating explicit branch structure between motif instances?

## Construction

- Consume the complete output of the triad enumerator.
- Represent each triad occurrence as a distinct motif-instance node, never merge instances across observations.
- Connect each motif instance to its three candidate identities with incidence edges carrying occurrence, observation, and context identifiers.
- Derive candidate motif-degree and shared-branch participation labels.
- Derive motif-to-motif adjacency only when they share at least one candidate identity.
- Preserve all motif nodes, incidence edges, and endpoint provenance.

## Interpretation limits

A shared branch node is a graph property only. It does not mean the candidate is linguistically central, semantically dominant, or the correct segmentation. No candidate, motif, or path is ranked or selected. Controlled authored fixture only; P2 remains blocked.
