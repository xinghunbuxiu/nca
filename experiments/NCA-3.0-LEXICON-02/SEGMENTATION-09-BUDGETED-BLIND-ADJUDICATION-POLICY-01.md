# SEGMENTATION-09 Budgeted Blind Adjudication Policy 01

Date: 2026-12-05
Status: IMPLEMENTED — exact-head CI pending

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
