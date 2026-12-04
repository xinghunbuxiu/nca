# COGNITION-FOUNDATION-02 — Independent-observation support sweep 01

Date: 2026-12-04

## Execution evidence

Dedicated workflow run **47292589470** succeeded on commit `9937a74f4f2051e83ef258d56e537a92e4496c31`:

- Raw candidate-discovery tests passed.
- Evaluator isolation tests passed.
- Controlled synthetic experiment completed.

## Results

The support threshold is the minimum number of distinct observation IDs containing a candidate. Each row reports the same detector evaluated at that threshold.

| Minimum distinct observations | Train precision | Train recall | Train F1 | Held-out precision | Held-out recall | Held-out F1 | Negative-control candidates |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 0.2995 | 1.0000 | 0.4610 | 0.3491 | 1.0000 | 0.5175 | 51 |
| 3 | 0.3441 | 1.0000 | 0.5120 | 0.4706 | 1.0000 | 0.6400 | 4 |
| 4 | 0.4068 | 1.0000 | 0.5783 | 0.6486 | 1.0000 | 0.7869 | 1 |
| 5 | 0.4764 | 1.0000 | 0.6454 | 0.8421 | 1.0000 | 0.9143 | 0 |
| 6 | 0.6194 | 1.0000 | 0.7649 | 0.9368 | 0.9271 | 0.9319 | 0 |

## Interpretation

The independent-observation support constraint substantially reduces random-control candidates and improves held-out precision in this deliberately repeated-motif dataset. At threshold 5, held-out precision is 0.8421 with full recall; at threshold 6, held-out precision is 0.9368, but recall falls to 0.9271.

However, training precision remains much lower than held-out precision at the same thresholds. This split asymmetry is a warning against selecting a threshold from held-out results or claiming robust generalization. The synthetic generator's repeated motif distribution is intentionally favorable to this detector.

The constraint measures recurrence across distinct observations. It does not establish meaning, wordhood, semantic consistency, or independent real-world evidence (the synthetic documents share one generator).

## Decision

- Keep the support threshold as an explicit, configurable evidence dimension.
- Do not silently choose threshold 5 or 6 as a universal default.
- Next experiment must stress distribution shift, accidental motif-like patterns, repeated templates, and source dependence.
- Context remains diagnostic only; this sweep does not show a context-based improvement.
- No claim of natural-language learning or autonomous cognition is justified.
