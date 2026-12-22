# SEG-11 Cross-Context Overlap Profiles — Design 01

## Research question

When two candidate hypotheses overlap in an observation, does the same candidate-pair geometry recur in multiple contexts? Does the pair preserve its relative offset and overlap length, or does it exhibit multiple geometries?

## Method

Use the occurrence-level candidate relationship network. Retain only overlap relations: partial overlap, containment, and same-span competition. For each edge, derive a structural signature from relation type, ordered candidate identities, relative start offset, and overlap length. Group exact signatures by context while retaining every occurrence pair and endpoint provenance.

## Interpretation

- A geometry observed in multiple contexts is recurrence of that exact occurrence-level relation.
- A geometry observed in one context is not a negative label for the candidate pair.
- Different offsets or overlap lengths remain distinct; no canonical alignment is chosen.
- Candidate-pair identity and geometry are descriptive structural properties, not lexical or semantic equivalence.

## Evidence boundary

Project-authored controlled fixture only. No external corpus, dictionary, POS labels, human segmentation gold, or natural-language validity claim. P2 remains blocked.
