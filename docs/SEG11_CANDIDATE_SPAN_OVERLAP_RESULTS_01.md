# SEGMENTATION-11 Candidate Span Overlap — Design and Results 01

## Purpose
Audit cross-candidate span intersections while preserving overlapping hypotheses and original occurrence records.

## Comparison domain
Only occurrences sharing the same event ID, source-node ID, and exact source-text snapshot are compared. Coordinates are zero-based, half-open Unicode code-point offsets. Different provenance groups are not compared.

## Relations
- `EQUAL`: identical intervals.
- `CONTAINS` / `CONTAINED_BY`: strict or inclusive containment.
- `PARTIAL_OVERLAP`: non-empty intersection without containment.
- Adjacent intervals are disjoint.

## Non-effects
An overlap does not merge candidate identities, duplicate or remove occurrences, or increase independent evidence. Event identity counts are descriptive only; they are not an independent-root count.

## Claim boundary
Controlled project-authored fixture only. This audit checks structural span relations, not linguistic boundary validity, wordhood, semantic validity, or P2. No natural-language corpus was downloaded.
