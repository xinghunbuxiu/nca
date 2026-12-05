# SEGMENTATION-09 Budgeted Blind Adjudication Policy 01

Date: 2026-12-05
Status: PASS — synthetic validation and blind-packet policy gate only

## Research question

Given a limited budget of independent adjudications, which target observations should NCA ask an independent adjudicator to review first, without showing that adjudicator the source answers?

## Policy

A deterministic, transparent triage heuristic ranks observations using four components:

1. Source disagreement among determinate answers.
2. Fraction of sources returning UNSURE.
3. Mean posterior standard deviation across distinct source-correlation groups represented in the observation.
4. Fraction of represented sources without calibration.

The four bounded components are summed with equal weights. One observation per context is selected by default; prior adjudicated and pending observations are skipped. Ties use stable target IDs.

The policy is not a probability of error, expected information gain, Bayesian target posterior, or learned optimal query policy. Equal weights are a declared baseline, not an empirically optimized choice. Source agreement is never treated as truth. Correlated sources contribute once to the reliability-uncertainty component.

## Blind independent adjudication

Each selected adjudicator packet contains only inquiry ID, target ID, raw text, and a neutral task prompt. It excludes source identities, source answers, reliability estimates, ranking score, and reason codes. The external adjudicator returns UNIT, NOT_UNIT, or UNSURE independently.

This gate selects questions only. It does not ingest answers, modify source calibration, or promote target labels. The next experiment must bind any adjudication answer to a committed inquiry digest and append an immutable feedback event before it can enter a later calibration run.

## Evaluation

Validation-only synthetic cases test disagreement priority, uncalibrated-source priority, correlation-group deduplication, blind packet contents, budget/context diversity, repeat suppression, deterministic ties, and malformed inputs.

No target gold is supplied to the policy. No final-heldout data is accessed. This does not demonstrate that the selected samples maximize information gain or improve real source reliability estimates.


## Exact-head CI verification

Initial policy/workflow head: 7923b26d2127369b450febbf0f767013cf0410d0. Integration-hardened head: e4c0e08a837563539eec617aee5b8714bb83add7.

- Push workflow [47539294987](https://github.com/xinghunbuxiu/nca/actions/runs/47539294987): SUCCESS, **192/192 tests passed**.
- PR workflow [47539300946](https://github.com/xinghunbuxiu/nca/actions/runs/47539300946): SUCCESS, **192/192 tests passed**.
- Both completed the SEGMENTATION-09 synthetic runner. With budget 2, the policy selected obs-02 and obs-03 because they exhibited disagreement, UNSURE responses, calibration uncertainty, and uncalibrated sources. Adjudicator packets contained only raw expression, target ID, and neutral prompt.
- The first workflow update accidentally duplicated the YAML workflow body and produced a failed no-job run. This infrastructure failure is preserved in SEGMENTATION-09-CI-FAILURE-01.md. The workflow was reconstructed and both corrected runs passed.
- Final-heldout remains sealed. No adjudication answers were ingested; no source posterior was changed.


## SEGMENTATION-07 integration hardening

A follow-up integration audit found that SEGMENTATION-07 target-worker response entries also include a `calibration_status` field, while the initial SEGMENTATION-09 selector accepted only the reduced two-field shape. The selector now validates and accepts the actual worker response shape, and `select_from_target_worker_output` joins raw public text to worker response patterns by exact target/context IDs. A new end-to-end test exercises the real SEGMENTATION-07 target worker validator and the SEGMENTATION-09 selector.

Integration-hardened PR workflow [47539547859](https://github.com/xinghunbuxiu/nca/actions/runs/47539547859): SUCCESS, **193/193 tests passed**. Push workflow [47539543268](https://github.com/xinghunbuxiu/nca/actions/runs/47539543268) completed the test and SEGMENTATION-09 runner steps successfully; final job cleanup was still pending at the time this report was updated.

This integration test closes the schema mismatch; it does not change the policy's heuristic or establish optimal information gain. No target gold or human adjudication was used.
