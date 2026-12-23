# SEG-11 Multi-Parent Lineage-Scoped Support Audit 02

## Purpose
Extend lineage-scoped support auditing to MERGE and RESTRUCTURE transitions with multiple parent candidate identities.

## Rules
- The canonical plural field is `derived_from_link_ids`.
- The legacy `derived_from_link_id` remains valid for one parent. If both fields occur, they must describe the same single parent; disagreement fails closed.
- Every referenced parent link must exist and parent candidate identities must be distinct.
- A multi-parent child link is valid only when all parent candidate IDs exactly match the source set of one explicit MERGE or RESTRUCTURE transition, and the child candidate is one of that transition's targets. Independent reachability through unrelated transitions is insufficient.
- Single-parent legacy derivations remain valid when the child is a descendant in candidate identity lineage.
- Parent ACCEPTED state is never inherited. Each active child link needs its own explicit PROPOSED-to-ACCEPTED lifecycle event.
- Occurrences and historical ownership remain unchanged; identity transitions do not create evidence.

## Fixture coverage
MERGE with two parents, RESTRUCTURE with multiple parents/targets, missing parent, unrelated parent transition composition, conflicting legacy/plural fields, single-parent legacy compatibility, and acceptance isolation.

## Evidence boundary
Project-authored controlled fixtures only. This is a provenance/state audit, not linguistic correctness or natural-language segmentation validation.
