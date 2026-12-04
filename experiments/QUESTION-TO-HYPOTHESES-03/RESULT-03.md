# QUESTION-TO-HYPOTHESES-03 — RESULT-03: training-only baseline correction

## Why this correction exists

A post-run methodology audit found that RESULT-02's majority baseline was calculated from the held-out outcomes themselves. That makes it a descriptive held-out majority/oracle, not a valid predictive baseline. The prior values are retained in RESULT-02 as originally reported, but must not be interpreted as a fair training-time baseline comparison.

## Correction

- The structural hypothesis set now freezes a majority outcome for each relation direction using training context signatures only.
- The held-out evaluator reads those frozen training majority outcomes and compares them against held-out outputs.
- Changing held-out content cannot change the baseline prediction.
- Added a regression test that evaluates two different held-out datasets and asserts the baseline prediction remains identical to the training-derived value.

## Validation

## Corrected controlled result

- Tested code HEAD: `6236783ec96a502a408e7e4315d8e1a0205138d5`
- Dedicated Push run: `47359122223` — success.\n- Dedicated PR run: `47359130265` — success; 8/8 focused tests and controlled experiment passed.
- Training-derived majority baseline on held-out observations:
  - LEFT_TO_RIGHT: predicted `丁。`, 0/2 correct, accuracy 0.00.
  - RIGHT_TO_LEFT: predicted `丙`, 0/2 correct, accuracy 0.00.
- Per-hypothesis outcomes remain: one MIXED_SUPPORT_AND_CHALLENGE, one SUPPORTS, two UNKNOWN.
- Full NCA CI run: `47359130046` — success (683-test suite) on the corrected baseline code HEAD `6236783ec96a502a408e7e4315d8e1a0205138d5`.

The corrected baseline is fixed from training signatures. It is not recalculated from held-out labels. The old RESULT-02 majority figures must not be used as predictive baseline evidence.

## Research boundary

This correction improves evaluation hygiene only. It does not add semantic understanding, improve the hypothesis grammar, or establish generalization.
