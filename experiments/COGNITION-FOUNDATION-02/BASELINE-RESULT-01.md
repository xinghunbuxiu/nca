# COGNITION-FOUNDATION-02 — Baseline result 01

Date: 2026-12-04

## Execution evidence

Dedicated workflow: **47292144728**, successful on commit `580e2df5dcd8f2583a1b769850d020260f8d52ff`.

- Raw candidate tests: 11/11 passed.
- Evaluator isolation tests: 3/3 passed.
- Controlled synthetic experiment completed successfully.

## Observed metrics

| Metric | Train | Held-out |
|---|---:|---:|
| Candidate values | 128 | 74 |
| Predicted occurrences | 641 | 279 |
| Gold target occurrences | 192 | 96 |
| True positives | 192 | 96 |
| False positives | 449 | 183 |
| Missed gold | 0 | 0 |
| Precision | 0.299532 | 0.344086 |
| Recall | 1.000000 | 1.000000 |
| F1 | 0.460984 | 0.512000 |

Negative control (shuffled characters): 51 candidate values and 107 candidate occurrences.

## Interpretation

The baseline recovered every intentionally repeated synthetic motif in both splits, but precision was poor: most emitted candidate occurrences were not latent target motifs. The negative control also produced many repeated substrings.

This is a **baseline quality failure**, despite successful execution and perfect recall. The reason is structural: minimum total occurrence count alone admits accidental repeated substrings.

The experiment therefore rejects the claim that raw substring frequency is sufficient for useful candidate discovery. It does not reject the broader cognition/learning research direction.

## Next hypothesis

Add a minimum independent-observation support constraint. A repeated substring should not qualify merely because it occurs many times in one observation; it should recur across multiple distinct observation IDs. Evaluate support thresholds on train and held-out separately and retain the false-positive tradeoff.

Context remains diagnostic only; no context-based semantic claim is made.
