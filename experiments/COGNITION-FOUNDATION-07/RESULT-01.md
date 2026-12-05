# COGNITION-FOUNDATION-07 RESULT-01

- Push workflow run: `47311134715`
- Tested HEAD: `6a5e23754381f367f0a877bdd0f77ff7dc838035`
- Job `noise-budget-induction`: success.
- Focused tests: 7/7 passed.
- End-to-end experiment: all assertions passed.

## Observed result

Training observations:
- 1 → B
- 2 → A
- 4 → B

The last observation conflicts with the parity pattern that fitted the earlier clean fixture.

| Setting | Candidate count | Mismatches per candidate |
|---|---:|---|
| Exact-fit budget 0 | 0 | n/a |
| Explicit mismatch budget 1 | 6 | exactly 1 for every candidate |

The six candidates remain separate. Their combined mismatch-index set is [0, 1, 2], meaning different candidate mappings challenge different training observations. This does not identify which observation is wrong. The experiment asserts one modulo-2 candidate predicts input 3 as B while explicitly marking the third training observation (index 2, input 4 → B) as a mismatch.

## Interpretation

The mismatch budget prevents a single contradiction from collapsing the entire candidate set, but it is not a learned noise model. The tolerance is externally supplied; the learner does not estimate error rates, delete examples, relabel data, or select a winner. A larger budget can preserve many weak or spurious candidates. Candidate enumeration is bounded and fails closed when the explicit cap is exceeded.

No probability calibration, robust generalization, open-domain induction, or natural-language learning is established.
