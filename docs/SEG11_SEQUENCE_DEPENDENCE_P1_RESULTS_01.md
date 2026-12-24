# SEGMENTATION-11 Sequence-Dependence P1 Results 01

Status: **COMPLETED DEVELOPMENT DIAGNOSTIC — NOT NATURAL-LANGUAGE EVIDENCE**

## Run provenance

- Repository: `xinghunbuxiu/nca`
- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
- Experiment commit: `8f9f91695007a00ab393ed07eed6f52e518fcdac`
- GitHub Actions run: `50823061070` — SEGMENTATION-11 Sequence Dependence, completed success
- Artifact: `seg11-sequence-dependence-p1`
- Artifact SHA-256: `1dd02950056a7e5a15a1b5b4af850d5376dea1fb40955904040470de5e8435f6`
- Input manifest SHA-256: `5059d46ecedac77abdcf9a5e3a484cb4c49aff0d0d8367f79f04329f1d983355`
- Evidence class: project-authored NCA-1.5a development corpus only.

## Frozen split and configuration

- Training observations: 14
- Held-out target observations: 6
- Null replicates: 32
- Candidate length range: 1–5 Unicode code points
- Minimum total occurrences: 3
- Minimum distinct training observations: 2
- Minimum left/right context diversity: 2
- Candidate cap: 64
- Generator input: observation ID and raw sentence only; gold facts and phenomenon labels were not passed to the proposer.

## Observed result

| Measure | Observed |
|---|---:|
| Eligible candidates before cap | 7 |
| Candidates retained | 7 |
| Multi-codepoint candidates | 0 |
| Held-out candidate surfaces | 4 |
| Held-out candidate occurrences | 6 |
| Held-out occurrences in unseen local contexts | 3 |
| Targets with no proposal | 2 |
| Adjacent held-out candidate pairs | 0 |
| Unseen adjacent held-out candidate pairs | 0 |

All seven discovered candidates were single code points:

| Candidate | Training occurrences | Distinct training observations | Left contexts | Right contexts |
|---|---:|---:|---:|---:|
| 于 | 5 | 5 | 3 | 4 |
| 国 | 5 | 5 | 3 | 3 |
| 果 | 4 | 3 | 3 | 3 |
| 动 | 3 | 3 | 3 | 2 |
| 是 | 3 | 3 | 2 | 3 |
| 物 | 3 | 3 | 2 | 2 |
| 猫 | 3 | 2 | 3 | 2 |

## Comparison with 32 frequency-preserving null replicates

| Measure | Observed | Null min | Null median | Null max |
|---|---:|---:|---:|---:|
| Candidates retained | 7 | 6 | 7 | 7 |
| Held-out candidate surfaces | 4 | 3 | 4 | 4 |
| Held-out occurrences | 6 | 4 | 6 | 6 |
| Occurrences in unseen local contexts | 3 | 4 | 6 | 6 |
| Targets with no proposal | 2 | 2 | 2 | 3 |

The observed candidate count and target hit count were not distinguishable from the null median in this small development run. The observed count of new local contexts was lower than the null median, not higher. This does **not** establish a statistically significant effect in either direction; the 32-replicate null is a limited diagnostic and this corpus is not a representative natural-language sample.

## Interpretation

This run did not demonstrate multi-codepoint candidate discovery. The proposer selected seven single-character candidates and no multi-character candidates. The observed results were broadly matched by the frequency-preserving null. The current experiment therefore provides no evidence that the proposer has learned reusable multi-character segmentation units.

This is a useful negative development result. It identifies a concrete limitation instead of treating a high candidate count as progress.

The zero adjacent-pair count is also inconclusive: with only single-codepoint candidates and six held-out sentences, the current target set did not provide an adjacent-candidate composition event to evaluate.

## Exploratory multi-codepoint sensitivity

A separately labeled sensitivity condition was run on the same frozen split and same 32 null seeds. It required a minimum candidate length of two code points and lowered minimum recurrence from three to two. This was added after inspecting the primary result, so it is exploratory and cannot replace the primary endpoint.

| Measure | Observed | Null min | Null median | Null max |
|---|---:|---:|---:|---:|
| Multi-codepoint candidates | 7 | 0 | 1.5 | 4 |
| Held-out candidate occurrences | 4 | 0 | 0 | 2 |
| Unseen adjacent target pairs | 0 | 0 | 0 | 0 |

The seven training candidates were `天下雨`, `物需要`, `猫属于`, `位于`, `动物`, `巴黎`, and `法国`. The target set contained four occurrences across three candidate surfaces. All 32 null replicates produced at most four candidates and at most two target occurrences. The observed data therefore showed more sequence-dependent recurrence than this particular null in this exploratory condition.

However, this does not establish wordhood or linguistic validity. The sample is small and project-authored; the recurrence threshold was lowered after the primary result; and all observed adjacent target pairs had already appeared in training. The experiment has not demonstrated novel recombination.

The updated runner is `experiments/run_segmentation11_sequence_dependence.py`. Its artifact was produced by GitHub Actions run `50823665934` (completed success) at commit `9dfef459bc8afe8b056b61b18ed5b4c023af2658`. Artifact SHA-256: `f11d5a3cd413617693f8b68699dddb8ad9768d312c5168a5d8384a3c741846b8`.

## Next controlled step

Do not tune further on this 20-example corpus. The next useful step is to freeze a larger, structurally diverse, project-authored development set with enough repeated multi-character sequences and held-out recombinations, then run the same primary and null protocol unchanged. In parallel, P2 remains blocked pending natural-source provenance, rights, derivative/reviewer permissions, and split identity verification.


## Qualification rerun — 2026-12-24

The frozen P1 diagnostic was rerun at qualification commit `eb2ee225ad6e22ff495143435b180e3872df26ed` without changing its primary endpoint or input manifest.

- NCA CI run: `51494045154` — completed success.
- SEGMENTATION-11 Sequence Dependence run: `51494045076` — completed success.
- SEGMENTATION-11 JCS Golden Vectors run: `51494045170` — completed success.
- Sequence artifact: `seg11-sequence-dependence-p1` (artifact ID `17730447558`).
- Downloaded artifact ZIP SHA-256: `278e48e9960e12aa0c14a73c7b508753013efdcf01a2fdbd9c9037a903842b17`.
- Input manifest SHA-256 remains `5059d46ecedac77abdcf9a5e3a484cb4c49aff0d0d8367f79f04329f1d983355`.

The rerun reproduces the same primary result: 14 training observations, 6 held-out observations, 32 null replicates, 7 retained candidates, zero multi-codepoint candidates, 6 held-out occurrences, and zero adjacent held-out candidate pairs. The primary endpoint still provides no evidence of useful multi-codepoint grouping over this null.

The separately reported threshold-sensitivity condition remains explicitly `POST_PRIMARY_EXPLORATORY_NOT_CONFIRMATORY`. Its higher multi-codepoint candidate count does not upgrade the primary finding and does not establish linguistic correctness, wordhood, natural-source eligibility, or generalization. P2 remains blocked.
