# SEGMENTATION-05 Source Noise and Disagreement Stress Gate 01

Date: 2026-12-05
Status: PASS — evidence-audit behavior only

## Research question

When feedback may be noisy, repeated, uncertain, or contradictory, can NCA preserve source provenance and disagreement without converting repetition or consensus into truth?

## Implementation

- `nca/segmentation05_source_consensus.py`: source-aware audit for one exact observation span.
- `tests/test_segmentation05_source_consensus.py`: seven tests.
- `experiments/run_segmentation05_source_noise_stress.py`: five predeclared synthetic response scenarios.

The audit is deliberately conservative:
- Repeated events from the same source count as one source, not independent corroboration.
- Agreement from distinct sources is reported as multi-source support, not truth.
- Support and rejection from different sources produce CONFLICT.
- UNSURE remains UNKNOWN and is not converted to rejection.
- Evidence is scoped to an exact observation/span; identical text in another context is not imported.
- No majority vote, source weighting, truth promotion, or reliability learning is implemented.

## Exact-head CI

Code/test HEAD: `b91e9473d96c0ae5598daf9dfffb9098f5acc921`

- Push workflow [47522394878](https://github.com/xinghunbuxiu/nca/actions/runs/47522394878), job `145681416751`: SUCCESS, **158/158 tests passed**.
- PR workflow [47522398893](https://github.com/xinghunbuxiu/nca/actions/runs/47522398893), job `145681429946`: SUCCESS, **158/158 tests passed**.
- Both executed the SEGMENTATION-05 stress runner successfully.

## Controlled scenarios

| Scenario | Audit result | Interpretation |
|---|---|---|
| One source says UNIT_HERE | SINGLE_SOURCE_SUPPORT | Cannot tell whether the single answer is correct |
| Same source repeats UNIT_HERE | SINGLE_SOURCE_SUPPORT | Two events, still one source; no independent corroboration |
| Two sources both say UNIT_HERE | MULTI_SOURCE_SUPPORT | Independent corroboration is recorded, not truth |
| One says UNIT_HERE, another says NOT_UNIT_HERE | CONFLICT | Preserve both source streams; no winner |
| One source says UNSURE | UNKNOWN | No forced NO or positive decision |

## Critical limitation discovered

A single confidently wrong source is observationally indistinguishable from a single correct source if no independently adjudicated calibration evidence is available. The current layer correctly reports SINGLE_SOURCE_SUPPORT, but cannot detect that it is wrong. Likewise, multi-source agreement can still be correlated or collectively wrong. Distinct source IDs are provenance labels, not proof of statistical independence.

This experiment does not estimate source accuracy, learn source reliability, assign Bayesian posteriors, or infer linguistic truth. It only verifies that the evidence record does not erase provenance, duplicate-source dependence, disagreement, uncertainty, or context locality.

## Next research question

To estimate source reliability, the next experiment must explicitly separate:
1. a calibration set with independently adjudicated answers;
2. an unlabelled target stream;
3. source-specific accuracy estimates with uncertainty;
4. correlated-source detection or an explicit assumption that sources are conditionally independent;
5. a decision policy that may abstain when calibration is insufficient.

Calibration labels must not leak into target inference. Reliability must not be inferred from agreement among the same unverified sources whose reliability is being estimated. No final-heldout access is authorized.
