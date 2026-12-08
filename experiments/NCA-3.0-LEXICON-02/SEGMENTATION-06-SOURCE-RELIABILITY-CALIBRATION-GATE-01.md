# SEGMENTATION-06 Source Reliability Calibration Gate 01

Date: 2026-12-05
Status: PASS — calibration-estimator behavior only

## Research question

Can source-specific response reliability be estimated from independently adjudicated calibration observations, while keeping unlabelled target evidence out of the estimator and representing uncertainty and source dependence honestly?

## Scope

Added `nca/segmentation06_source_calibration.py`, eight tests, and a deterministic synthetic sanity runner.

- Per-source correctness counts update an explicit Beta(alpha, beta) prior.
- The posterior mean and variance are reported, with a clipped normal-approximation 95% uncertainty band. This band is **not** an exact Bayesian credible interval.
- Sources sharing an explicitly declared correlation group are marked `SHARED_CORRELATION_GROUP`; likelihood multiplication across them is prohibited by the output warning.
- Unique group IDs are explicitly not treated as proof of statistical independence.
- Sources with no calibration observations retain the prior and are marked `UNCALIBRATED`.
- Duplicate calibration IDs, unknown sources, invalid priors, and non-calibration record types are rejected.

## Synthetic sanity case

With Beta(1,1) prior, source-A has two correct and one incorrect calibration responses, producing Beta(3,2), posterior mean 0.6. Source-B has one correct response, producing Beta(2,1). Both are assigned to one correlation group and therefore cannot silently be multiplied as independent likelihoods.

## Exact-head CI

Exact code/test HEAD: `f371ed2edf15fc19925698d5ccc11cdc233e609d`.

- Push workflow [47525359636](https://github.com/xinghunbuxiu/nca/actions/runs/47525359636), job `145690620458`: SUCCESS; SEGMENTATION-06 tests and runner completed.
- PR workflow [47525363687](https://github.com/xinghunbuxiu/nca/actions/runs/47525363687), job `145690632060`: SUCCESS, **166/166 tests passed**; all 22 workflow steps completed.

## Critical limitations

This gate estimates response accuracy only against supplied adjudicated calibration labels. It does not establish that adjudication is infallible, that calibration observations represent target conditions, or that reliability is stationary over time.

This implementation is a pure calibration estimator; it does not yet implement target-hypothesis posterior aggregation or a decision policy. Target responses are not accepted by the estimator API. The current gate does not yet establish an OS-level isolation boundary between calibration-label handling and target inference; Python type checks are not a security boundary. A later process-isolation gate must prove that calibration labels are absent from target learner input.

The uncertainty band uses a normal approximation and must not be described as an exact credible interval. No final-heldout data was accessed.
