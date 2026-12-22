# SEG-11 Candidate Support Link Lifecycle — Design 02

## Added audit contract
Every lifecycle decision now requires a unique decision ID, reviewer ID, timezone-aware ISO-8601 timestamp, rationale, evidence references, and expected link revision. Revisions advance exactly once per accepted event. A stale revision is rejected, preventing two concurrent adjudicators from silently overwriting one another. Event timestamps must be monotonic per link.

## Retained semantics
Occurrence records remain immutable. Only ACCEPTED support links count. Split/merge does not implicitly inherit support. Retraction affects only the association. No automatic winner is selected.

## Evidence boundary
Controlled fixtures test lifecycle bookkeeping and optimistic concurrency only. They do not establish natural-language validity, gold segmentation, or P2 readiness. Reviewer identity is an asserted field, not a cryptographic signature; signed receipts remain future work.
