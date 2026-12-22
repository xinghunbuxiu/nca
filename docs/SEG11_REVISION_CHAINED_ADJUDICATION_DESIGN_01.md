# SEG-11 Revision-chained adjudication 01

## Contract
This layer extends multi-reviewer conflict preservation across successive link revisions. Submissions and resolutions are immutable audit records. Effective link state advances only through explicit resolution.

## Replay rules
- Each submission declares the revision it reviewed.
- Conflicting submissions at one revision create a deterministic conflict identity.
- A resolution references the complete set of submissions made before its timestamp, selects one submitted position, and supplies adjudicator, rationale, and evidence references.
- After a resolution advances the link revision, later submissions against an older revision remain visible as `STALE_REVISION` and cannot change effective state.
- A future-revision submission without an explicitly resolved predecessor is rejected.
- Multiple rounds replay by revision, not input order.
- Timestamps are parsed as timezone-aware ISO-8601 and normalized to UTC.

## Scope boundary
Controlled fixtures validate revision chaining and stale-submission handling only. They do not establish segmentation quality, linguistic correctness, or natural-corpus performance.

## Late-arrival semantics
A submission timestamped strictly after the explicit resolution for its expected revision is retained as stale. A submission timestamped before that resolution belongs to the pre-resolution evidence set; if omitted from the resolution receipt, replay fails closed rather than silently accepting an incomplete receipt.
