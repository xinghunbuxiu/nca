# SEG-11 Joint Span / Candidate Lineage / Evidence Audit — Design 01

## Objective
Cross-check three existing ledgers without collapsing them: candidate span overlap, candidate identity evolution, and root-event/source independence.

## Contracts
- Candidate hypotheses are many-to-many associations over immutable occurrences. The original `candidate_id` remains the archival owner; additional `HYPOTHESIS_SUPPORT` links reference the existing occurrence ID and never clone the occurrence.
- Hypothesis support is calculated from linked occurrence event IDs and the shared event-root ledger; each root is counted once per hypothesis.
- Preserve each original occurrence exactly once, with its candidate owner, event, source, timestamp, context, exact source snapshot, and explicit Unicode-code-point half-open span.
- Candidate transitions describe hypothesis identity only. They never create or duplicate occurrences.
- Event roots are resolved only by the existing evidence-accounting DAG. A derived event's source remains observed provenance, not an independent root source.
- Missing, cyclic, or conflicting parent declarations remain unresolved under the existing resolver.
- Span overlap is computed only inside the same event/source/exact-snapshot group. It is never interpreted as independent evidence.
- Equal spans from distinct root events remain distinct root events.

## Controlled fixture results
The runner covers two independent roots (one derived event from the first root), a missing-parent event, multiple candidate hypotheses over a shared root, overlapping spans, and a candidate revision. It checks cross-layer occurrence inventory equality and candidate support root sets.

## Claim boundary
Project-authored controlled fixtures validate software accounting and provenance invariants only. They do not establish natural-language boundaries, semantic correctness, annotator agreement, or P2 readiness. P2 remains blocked; no natural-language corpus is acquired by this experiment.
