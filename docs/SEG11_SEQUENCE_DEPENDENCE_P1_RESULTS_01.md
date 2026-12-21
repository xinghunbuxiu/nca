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

## Next controlled step

Run a separately labeled **exploratory threshold-sensitivity analysis** on the same frozen split:

1. Keep the same input observations, held-out split, candidate cap, and 32 null seeds.
2. Lower the minimum recurrence threshold only in a separately reported sensitivity condition; do not replace the primary result.
3. Compare candidate lengths, recurrence, context diversity, held-out projection, and null ranges.
4. Preserve empty results and abstentions.
5. Do not select the threshold based on held-out target behavior or call a threshold-sensitive candidate a word.

A more decisive study still requires a larger, eligible natural-source corpus and independent blinded evaluation. P2 remains blocked pending source provenance, rights, derivative/reviewer permissions, and split identity verification.
