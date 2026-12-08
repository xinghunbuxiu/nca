# SEGMENTATION-08 Calibration Transfer and Source Drift Audit 01

Date: 2026-12-05
Status: PASS — synthetic validation and process/API boundary gate only

## Research question

Can source reliability estimated from adjudicated calibration examples be assumed to transfer to new target materials? What can an unlabelled target learner observe when a source's correctness changes?

## Design

- Reuses the SEGMENTATION-06 Beta-Binomial calibration estimator without allowing target evidence to update its posterior.
- Reuses the SEGMENTATION-07 calibration/target subprocess separation.
- Adds a distinct evaluator subprocess. Only this evaluator receives private target gold and the target worker's response patterns.
- Evaluator returns per-source aggregate counts, target accuracy, calibration-to-target gap, and a coarse audit status. It never returns per-example correctness or target gold.
- Target learner receives only unlabelled target observations and reduced calibration estimates. It never receives target gold.
- Low target sample counts (<5 answered source responses) are labelled INSUFFICIENT_TARGET_SAMPLE, regardless of the apparent gap.
- Shared source correlation groups remain explicit. Distinct group IDs are not proof of statistical independence.

## Synthetic scenarios

The test fixture includes a stable profile, a degraded target profile, and an improved target profile. The evaluator can identify calibration/target discrepancy retrospectively when target gold is supplied to the evaluator. This is deliberately not presented as a capability of the unlabelled target learner.

## Fundamental identifiability limit

Without target gold, independently adjudicated feedback, or another justified external measurement, a target learner observing only raw responses cannot identify whether a source has become more or less accurate. A changed response distribution may be caused by changed task mix, context, ambiguity, or source reliability. Distribution shift is observable; correctness drift is not identifiable from unlabelled responses alone.

Therefore this gate does **not** implement unsupervised drift detection, source trust adaptation, posterior transfer, or target-driven calibration updates. It is a controlled retrospective audit that demonstrates both stable transfer and failure under synthetic shift.

## Metrics and thresholds

- Calibration posterior mean from SEGMENTATION-06.
- Target answered/correct counts and empirical accuracy from evaluator-only gold.
- Difference: target empirical accuracy minus calibration posterior mean.
- Descriptive status threshold: absolute gap >= 0.20 with at least five answered target responses. This is a diagnostic threshold, not a statistical significance test or confidence interval.
- Fewer than five target answers: INSUFFICIENT_TARGET_SAMPLE.

## Security boundary

The target gold is passed only to a separate evaluator subprocess, never to calibration or target worker payloads. This is process/API separation, not an OS sandbox. The trusted coordinator handles private target gold in memory; same-user process inspection and host compromise are outside the threat model.

## Scope limits

This synthetic validation is small and deterministic. It does not establish real-world calibration transfer, causal source drift, calibrated confidence intervals for the target gap, source reliability learning, or autonomous linguistic understanding. Final-heldout remains sealed.


## Exact-head CI verification

Corrected head: 2a6d2249bf99506862509360ec7f757e6b470376.

PR workflow [47537437214](https://github.com/xinghunbuxiu/nca/actions/runs/47537437214), job 145727908122: SUCCESS, **183/183 tests passed**. The workflow completed all 24 experiment/test steps, including the SEGMENTATION-08 runner.

The first run failed 8/183 tests because the coordinator forwarded extra target-worker fields to the evaluator's strict schema. This failure is preserved in SEGMENTATION-08-CI-FAILURE-01.md; the coordinator now explicitly projects target observations to target_id/response_pattern before sending them to the evaluator. Corrected PR run passed.

Synthetic runner: stable source calibration mean 0.833 vs target accuracy 1.000 (gap +0.167, no large gap under the descriptive 0.20 threshold); degraded source 0.917 vs 0.500 (gap -0.417, TARGET_BELOW_CALIBRATION); improved source 0.250 vs 1.000 (gap +0.750, TARGET_ABOVE_CALIBRATION). These are six synthetic target cases per source, not statistically conclusive real-world estimates. The seven tests additionally verify that three target cases produce INSUFFICIENT_TARGET_SAMPLE.

No final-heldout data was accessed. This validates the evaluator's retrospective arithmetic and process contracts only; it does not make drift identifiable to an unlabelled learner.
