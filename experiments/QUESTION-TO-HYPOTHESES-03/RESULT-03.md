# QUESTION-TO-HYPOTHESES-03 — RESULT-03: training-only baseline correction

## Why this correction exists

A post-run methodology audit found that RESULT-02's majority baseline was calculated from the held-out outcomes themselves. That makes it a descriptive held-out majority/oracle, not a valid predictive baseline. The prior values are retained in RESULT-02 as originally reported, but must not be interpreted as a fair training-time baseline comparison.

## Correction

- The structural hypothesis set now freezes a majority outcome for each relation direction using training context signatures only.
- The held-out evaluator reads those frozen training majority outcomes and compares them against held-out outputs.
- Changing held-out content cannot change the baseline prediction.
- Added a regression test that evaluates two different held-out datasets and asserts the baseline prediction remains identical to the training-derived value.

## Validation

Pending CI on the corrected implementation. Do not treat the old RESULT-02 baseline figures as predictive baseline evidence.

## Research boundary

This correction improves evaluation hygiene only. It does not add semantic understanding, improve the hypothesis grammar, or establish generalization.
