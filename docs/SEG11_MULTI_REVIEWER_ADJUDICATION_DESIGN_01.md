# SEG-11 Multi-reviewer Adjudication 01

## Purpose
Separate immutable reviewer submissions from effective support-link lifecycle state. Two reviewers may submit opposing proposals against the same link revision without one silently overwriting the other.

## Rules
- A submission is append-only and records reviewer, submission ID, link, expected revision, timestamp, proposed state, rationale, and evidence references.
- At most one submission per reviewer/link/revision is accepted by this fixture contract.
- Timestamps are parsed as ISO-8601 and normalized to UTC for temporal comparisons.
- Different proposed states at the same link revision create an unresolved conflict. The effective link remains unchanged.
- Identical proposed states are not treated as disagreement; they still do not mutate the effective link.
- No majority rule, arrival-order winner, or automatic tie-break exists.
- Resolution must identify an adjudicator, occur after all submissions, reference the exact complete set of conflicting submission IDs, choose one of the submitted positions, and include rationale/evidence.
- Only explicit resolution advances the effective revision.
- Output ordering is deterministic and independent of input submission order.

## Scope boundary
The controlled fixture validates conflict preservation and explicit resolution only. It does not validate segmentation, linguistic boundaries, or natural-corpus performance.
