# SEGMENTATION-11 Candidate / Span Lineage — Design and Results 01

## Scope
This controlled fixture audits whether candidate identity transitions preserve the exact historical occurrence provenance and source span.

## Coordinate contract
- Coordinate system: `UNICODE_CODEPOINT`.
- Origin: zero-based.
- Interval: half-open `[start, end)`.
- Reference: the exact immutable `source_text_snapshot` string.
- No implicit conversion from UTF-8 byte offsets or UTF-16 code units.
- Unknown, missing, contradictory, or unsupported coordinate metadata is rejected rather than normalized.

## Structural rules
- Revision retains the historical occurrence's original candidate owner and span.
- Split may attach explicit child-candidate subspan mappings, each constrained to the original source span. It never duplicates the occurrence.
- Merge retains each source occurrence and its separate span; overlapping spans are not collapsed into a synthetic span.
- Event identity, source node, timestamp, and context remain attached to each occurrence.
- Candidate transitions do not create independent evidence.

## Controlled fixture outcome
The runner emits machine-readable JSON and a Markdown trace. Tests cover Unicode supplementary-plane characters, split subspans, merge provenance, unsupported coordinate systems, missing metadata, out-of-bounds spans, and invalid mappings.

## Claim boundary
This is a provenance and coordinate-integrity test using project-authored fixtures. It does not establish linguistic boundary correctness, wordhood, semantic validity, or P2 performance. P2 remains blocked; no natural-language corpus was downloaded.
