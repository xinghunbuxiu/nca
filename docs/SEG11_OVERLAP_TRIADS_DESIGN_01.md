# SEG-11 Three-Candidate Overlap Triads — Design 01

## Question

Can the occurrence-level pairwise overlap network expose connected structures involving three distinct candidate identities, while retaining chain, triangle, and competing branch combinations without selecting a path?

## Method

1. Build the existing occurrence relationship network without changing its generator or pairwise relation rules.
2. Keep same-observation structural edges only: partial overlap, containment, and same-span competition.
3. Enumerate every three-occurrence combination with three distinct candidate IDs.
4. Retain a triad only when its induced structural edges connect all three occurrences. Two edges form a connected chain; three form a triangle.
5. Normalize spans relative to the leftmost occurrence and group only exact geometry/topology signatures. Keep all absolute spans, occurrence IDs, contexts, and endpoint provenance.
6. Do not cap enumeration, rank motifs, select a path, or infer a linguistic unit.

## Invariants

- Occurrence rows are not deduplicated.
- Triads never cross observation boundaries.
- Candidate identities in a triad are distinct.
- Every connected triad is retained; no silent truncation.
- Chain and triangle topologies remain distinguishable.
- Context recurrence is descriptive only, not independent-evidence accounting.

## Claim boundary

This module measures same-observation, occurrence-level three-candidate overlap topology. It does not establish wordhood, semantic validity, morphological structure, or correct segmentation. Authored fixtures validate mechanics only. P2 natural-corpus evaluation remains blocked pending corpus-rights and protocol approval.
