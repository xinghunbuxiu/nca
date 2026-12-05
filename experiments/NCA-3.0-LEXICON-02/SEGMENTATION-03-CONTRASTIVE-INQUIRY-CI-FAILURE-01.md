# SEGMENTATION-03 Contrastive Inquiry — CI Failure 01

Date: 2026-12-05
Workflow: [47505525296](https://github.com/xinghunbuxiu/nca/actions/runs/47505525296)
Job: `145628810032`
Tested commit: `b55f56f0809718cc6f91570beedf1f002b6c2da6`
Result: FAILED — 124/125 tests passed.

## Failure

Test: `test_rejects_uncovered_registered_candidate_and_invalid_tiling`

The fixture used a span [3,4) with candidate ID `right`, but the registered candidate occurrence was [2,4). The protocol correctly rejected the supplied [3,4) span as an unregistered occurrence before reaching the later tiling check. The test expected the error text `tile the region`, so its expectation did not match the earlier and correct validation failure.

## Classification

Test-fixture/expectation defect. The implementation correctly rejected an invented or unregistered candidate span. No hidden labels or final-heldout data were involved.

## Corrective action

Split the assertions into two distinct cases:
1. An invented [3,4) span must fail as unregistered.
2. A valid tiling that omits another registered overlapping candidate must fail the candidate-inventory coverage check.

Do not change the protocol's validation order merely to satisfy the incorrect assertion. Preserve this failure record permanently.
