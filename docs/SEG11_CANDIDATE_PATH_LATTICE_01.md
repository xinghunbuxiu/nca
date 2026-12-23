# SEG-11 Candidate Path Lattice 01

## Purpose
Project candidate occurrences and their adjudication states into an offset DAG. This provides a structural representation of alternative span combinations without choosing a segmentation.

## Graph semantics
- Each exact Unicode-code-point candidate span is a directed arc from start offset to end offset.
- Each arc retains occurrence identity, candidate identity, support-link IDs, lifecycle states, revisions, source snapshot and available event/source provenance.
- Overlapping spans remain parallel competing arcs. No candidate is deduplicated or silently preferred.
- Rejected and retracted arcs remain in the audit record but are excluded from current candidate paths.
- Multiple support links for one occurrence are retained; the arc is eligible if at least one associated link is PROPOSED or ACCEPTED.
- Every source code point also has an `UNRESOLVED_SOURCE_COVERAGE` edge. It exists only to represent uncovered source material and explicitly makes no token-boundary claim.

## Path counts
Dynamic programming counts complete candidate-only paths under two policies: ACCEPTED-only and PROPOSED-or-ACCEPTED. A separate coverage-path count includes unresolved coverage edges. Paths are not enumerated because their number can grow combinatorially. Counts do not rank or select a path.

## Claim boundary
The graph is a candidate-coverage structure, not linguistic segmentation validity. A complete candidate path only means the supplied spans tile the exact source snapshot. It does not prove that any span is a word, morpheme, lexical unit, or semantically valid segment. Controlled fixtures validate mechanics only; P2 natural-language evaluation remains separate.
