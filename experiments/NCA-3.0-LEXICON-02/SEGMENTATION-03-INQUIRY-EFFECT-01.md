# SEGMENTATION-03 Inquiry Effect — One-Answer Comparison 01

Date: 2026-12-05  
Status: PASS — CI verified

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

## Verified result

Workflow [47502983469](https://github.com/xinghunbuxiu/nca/actions/runs/47502983469), job `145620943932`, triggered by commit `4c1264980e782bf4271b44d5f3fbb4c53b25bae0`: SUCCESS; 109/109 tests passed and every experiment step succeeded.

Observed controlled metrics:

| Path | Before | After | Change |
|---|---:|---:|---:|
| No inquiry | 3 non-decisive occurrences | 3 | 0 |
| One inquiry + synthetic UNIT_HERE answer | 3 | 2 | 1 resolved occurrence |
| One inquiry + UNSURE answer | 3 | 3 | 0 |
| One inquiry + contradictory response | 3 | 3 | 0; conflict retained |

The synthetic positive-answer path reports a 33.33% reduction in non-decisive candidate occurrences for this three-candidate fixture. The broader region decision remains `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES` with two unresolved alternatives; this is not full disambiguation.

## Expected interpretation

The controlled synthetic case is expected to move one occurrence from non-decisive to decisive, while the no-inquiry path remains unchanged. This is evidence-ingestion throughput only. The teacher answer is supplied by the fixture, not discovered by NCA. It does not measure whether the question itself is linguistically meaningful, whether a real teacher would answer reliably, or whether the learner independently acquired a concept.

## Limits

No hidden gold, validation labels, or final-heldout records are accessed. No autonomous learning, semantic understanding, or lexical generalization is claimed. Final-heldout remains sealed.
