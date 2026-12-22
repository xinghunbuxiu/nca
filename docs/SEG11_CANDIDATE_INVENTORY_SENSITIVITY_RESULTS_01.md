# SEGMENTATION-11 Candidate Inventory Sensitivity — Results 01

## Scope

Five project-authored controlled cases compare a single exact candidate, matched-length competitors, and length-imbalanced competitors. Only candidate strings and target strings enter the enumerator. Expected spans are evaluator-only annotations. The core proposer is unchanged, all qualifying hypotheses are retained, and no winner is selected.

Thresholds are the existing defaults: candidate coverage 2/3, target coverage 2/3, and maximum length delta 1. No natural-language corpus was downloaded; P2 remains BLOCKED.

## Results

| Case | Candidate lengths | Candidates on expected span | Expected-span ranks | Total hypotheses |
|---|---|---|---|---:|
| exact-single / 青石桥 | 3 | 青石桥 | 1 | 3 |
| full-span-matched-length / 青石桥 | 3, 3, 3 | 青云桥、青松桥、青石桥 | 4, 4, 1 | 5 |
| full-span-length-imbalanced / 青石桥 | 3, 4, 4 | 青松石桥、青石松桥、青石桥 | 2, 2, 1 | 5 |
| partial-span-matched-length / 青桥 | 3, 3, 3 | 青云桥、青松桥、青石桥 | 1, 1, 1 | 3 |
| low-coverage-length-imbalanced / 青石桥 | 3, 4, 4 | 青石桥 | 1 | 3 |

## Interpretation

1. **Ambiguity depends on the observed span and candidate inventory.** For target `青桥`, all three equal-length candidates satisfy the existing coverage constraints and tie at rank 1. The enumerator preserves all three.
2. **A full-span target can retain length-imbalanced alternatives.** For `青石桥`, the two four-codepoint candidates each align three codepoints and remain hypotheses. Their normalized LCS similarity is approximately 0.857 versus 1.0 for the exact candidate; both share rank 2.
3. **Candidate coverage is an explicit admission boundary.** In the low-coverage case, the four-codepoint alternatives align only two codepoints against the three-codepoint target, yielding candidate coverage 1/2, below 2/3. They are excluded while remaining within the configured maximum length delta. This is a threshold consequence, not evidence of linguistic invalidity.
4. **Rank is inventory-sensitive.** Adding candidates creates additional subspan hypotheses; the exact candidate's full-span hypothesis is rank 1 in the full-span cases, but equal-ranked alternatives can dominate a shorter target span. The dense rank is a diagnostic ordering, not a calibrated confidence or correctness measure.

These observations are limited to the five authored cases. They do not establish Chinese wordhood, morphology, semantics, or generalization.
