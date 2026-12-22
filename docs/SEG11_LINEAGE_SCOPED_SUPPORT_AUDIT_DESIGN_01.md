# SEG-11 Lineage-Scoped Support Audit 01

## Purpose
Verify that support links remain scoped to their candidate identity through split, merge, revision, and restructure lineage.

## Rules
- A derived support link must reference an existing parent link.
- Its candidate identity must be a descendant of the parent candidate in the explicit identity-lineage graph.
- Parent ACCEPTED state is never inherited by a child link.
- Every currently ACCEPTED link must have its own explicit PROPOSED-to-ACCEPTED lifecycle event.
- Parent links and occurrence provenance remain immutable; new support is a separate link with its own review history.
- Candidate lineage does not create evidence and does not duplicate occurrences.

## Evidence boundary
Project-authored controlled fixture only. This is a provenance and state-isolation audit, not a claim about linguistic correctness.

CI fixture note: adversarial state mutation resolves the child link by its stable link_id, never by row position.
