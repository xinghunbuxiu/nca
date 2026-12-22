# SEGMENTATION-11 Alignment Robustness Matrix — Results 01

## Scope and evidence class

This run evaluates 15 project-authored controlled scenarios. It is an engineering diagnostic for the existing edit-alignment hypothesis enumerator, not a natural-language evaluation. No natural corpus was downloaded. P2 remains BLOCKED.

The candidate inventory was frozen as `青石桥`, `青松桥`, and `云舟`. Expected spans, scenario families, and edit descriptions were consulted only after enumeration. They were not passed to the enumerator. The core candidate proposer was not modified. All qualifying hypotheses were retained; no winner or composite boundary score was calculated.

## Aggregate results

| Scenario family | Scenarios | Expected spans recovered | Expected span rank 1 | Hypotheses | Off-target hypotheses |
|---|---:|---:|---:|---:|---:|
| Context perturbation | 4 | 4 | 4 | 24 | 16 |
| Edit-position perturbation | 9 | 9 | 5 | 26 | 15 |
| Candidate competition | 2 | 2 | 2 | 6 | 2 |
| **Total** | **15** | **15** | **11** | **56** | **33** |

## Main observations

1. **Context-only perturbations were stable in this fixture.** All four expected spans were recovered and ranked first under left, right, and bilateral context additions. This only demonstrates stability for these exact strings and the frozen candidates.
2. **Edit-position perturbations expose rank instability despite span recovery.** All nine annotated spans were present, but only five ranked first. Insertions at the left and right edges, and substitutions at the left and right edges, ranked below another hypothesis. This is evidence that the inspection order can favor a shorter or locally cleaner alignment even when the evaluator's expected span remains in the hypothesis inventory.
3. **Middle substitution preserves ambiguity.** In `青新桥`, both `青石桥` and `青松桥` produce hypotheses on the same expected span. The system retains both rather than collapsing them. The full endpoint rates are all 1.0 for both candidates in this small example, illustrating that endpoint agreement does not identify which candidate is appropriate.
4. **Candidate competition is not resolved by endpoint agreement.** In `青桥`, both candidates share the same two-character target span and both receive full endpoint agreement. This is the intended ambiguity-preserving behavior, not a successful adjudication.

## Interpretation boundary

Expected-span recovery is not wordhood evidence. Rank 1 is an inspection order, not a linguistic correctness judgment. The four endpoint rates remain separate descriptive measurements; they are not a calibrated boundary probability and are not combined into a score. These results do not establish morphology, semantics, generalization, or Chinese word segmentation quality.

The next engineering question is whether the same ranking pattern persists when candidate inventories are varied systematically (including matched-length and length-imbalanced competitors), and whether ambiguity is explicitly represented at the observation/family level rather than merely as a list of hypotheses.
