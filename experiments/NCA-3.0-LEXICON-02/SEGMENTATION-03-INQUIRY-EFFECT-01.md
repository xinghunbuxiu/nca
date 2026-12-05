# SEGMENTATION-03 Inquiry Effect — One-Answer Comparison 01

Date: 2026-12-05  
Status: IMPLEMENTED; CI RESULT PENDING

## Question

Does one committed inquiry followed by one controlled answer reduce the number of non-decisive candidate occurrences compared with no inquiry?

## Measurement

The controlled fixture contains three overlapping candidate occurrences in one observation. The metric counts statuses other than `SUPPORTED_HERE` and `REJECTED_HERE` as uncertainty burden; this deliberately counts `CONFLICT` as unresolved rather than incorrectly treating conflict as certainty.

Two paths are compared:
- No-inquiry: same candidate store before/after, no feedback event.
- One-inquiry: deterministic maximum-overlap selection, inquiry commitment, then one controlled synthetic `UNIT_HERE` response.

Additional controls:
- `UNSURE` response must not reduce uncertainty burden.
- Contradictory responses must remain `CONFLICT` and must not be counted as resolution.
- The occurrence decision engine must continue to report unresolved alternatives after only one of three candidates is answered.

## Expected interpretation

The controlled synthetic case is expected to move one occurrence from non-decisive to decisive, while the no-inquiry path remains unchanged. This is evidence-ingestion throughput only. The teacher answer is supplied by the fixture, not discovered by NCA. It does not measure whether the question itself is linguistically meaningful, whether a real teacher would answer reliably, or whether the learner independently acquired a concept.

## Limits

No hidden gold, validation labels, or final-heldout records are accessed. No autonomous learning, semantic understanding, or lexical generalization is claimed. Final-heldout remains sealed.
