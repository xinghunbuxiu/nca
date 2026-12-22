# SEGMENTATION-11 Edit-Alignment Hypotheses — Development Run 01

**Evidence class:** project-authored controlled fixture only.  
**Role:** separate analysis probe; the candidate generator is unchanged.  
**Selection:** none. Every qualifying candidate/span/alignment hypothesis is retained.

## Reproducibility

- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
- Run commit: `8e74cc9a25ce072bb3a8e5b05abb8a5628ba75d7`
- Workflow: [SEGMENTATION-11 Sequence Dependence](https://github.com/xinghunbuxiu/nca/actions/runs/50833339936)
- Baseline candidates: 青石桥, 云舟
- Source-family overlap: 0
- Thresholds: candidate coverage >= 0.667; target coverage >= 0.667; length delta <= 1
- Generator modified: no
- Gold labels used by generator: no
- Expected spans passed to generator: no

## Hypothesis inventory

| Target | Text | Candidate | Span | Similarity | Inspection rank |
|---|---|---|---|---:|---:|
| rv-te-context | 新云舟旧 | 云舟 | [0, 3) = 新云舟 | 0.800 | 2 |
| rv-te-context | 新云舟旧 | 云舟 | [1, 3) = 云舟 | 1.000 | 1 |
| rv-te-context | 新云舟旧 | 云舟 | [1, 4) = 云舟旧 | 0.800 | 2 |
| rv-te-context-long | 前缀青石桥后缀 | 青石桥 | [1, 4) = 缀青石 | 0.667 | 6 |
| rv-te-context-long | 前缀青石桥后缀 | 青石桥 | [1, 5) = 缀青石桥 | 0.857 | 2 |
| rv-te-context-long | 前缀青石桥后缀 | 青石桥 | [2, 4) = 青石 | 0.800 | 4 |
| rv-te-context-long | 前缀青石桥后缀 | 青石桥 | [2, 5) = 青石桥 | 1.000 | 1 |
| rv-te-context-long | 前缀青石桥后缀 | 青石桥 | [2, 6) = 青石桥后 | 0.857 | 2 |
| rv-te-context-long | 前缀青石桥后缀 | 青石桥 | [3, 5) = 石桥 | 0.800 | 4 |
| rv-te-context-long | 前缀青石桥后缀 | 青石桥 | [3, 6) = 石桥后 | 0.667 | 6 |
| rv-te-delete | 青桥 | 青石桥 | [0, 2) = 青桥 | 0.800 | 1 |
| rv-te-insert | 青石新桥 | 青石桥 | [0, 2) = 青石 | 0.800 | 2 |
| rv-te-insert | 青石新桥 | 青石桥 | [0, 3) = 青石新 | 0.667 | 3 |
| rv-te-insert | 青石新桥 | 青石桥 | [0, 4) = 青石新桥 | 0.857 | 1 |
| rv-te-insert | 青石新桥 | 青石桥 | [1, 4) = 石新桥 | 0.667 | 3 |
| rv-te-substitute | 青石梁 | 青石桥 | [0, 2) = 青石 | 0.800 | 1 |
| rv-te-substitute | 青石梁 | 青石桥 | [0, 3) = 青石梁 | 0.667 | 2 |

## Evaluation-only span audit

- Expected target spans recovered: **5/5**
- Expected spans ranked first: **4/5**
- Hypotheses on expected spans: 5
- Off-target span hypotheses: 12
- Total hypotheses: 17
- Expected span metadata was evaluator-only and was not passed to the proposer or enumerator.

| Target | Expected span | Best inspection rank | Top-rank ties | On-span hypotheses | Off-target hypotheses |
|---|---|---:|---:|---:|---:|
| rv-te-context | [1, 3) = 云舟 | 1 | 1 | 1 | 2 |
| rv-te-context-long | [2, 5) = 青石桥 | 1 | 1 | 1 | 6 |
| rv-te-delete | [0, 2) = 青桥 | 1 | 1 | 1 | 0 |
| rv-te-insert | [0, 4) = 青石新桥 | 1 | 1 | 1 | 3 |
| rv-te-substitute | [0, 3) = 青石梁 | 2 | 1 | 1 | 1 |

## Observed ranking pathology

For the substitution target `青石梁`, the full expected span [0, 3) has LCS length 2 and normalized similarity 2/3. The shorter exact shared subsequence `青石` at [0, 2) has similarity 0.8 and is therefore ranked first.

This is a concrete counterexample to treating normalized LCS similarity as a boundary score. It is an inspection-order heuristic only. A high score can reward a short shared subsequence while suppressing a wider plausible span. The hypotheses must remain visible; the rank must not select a segmentation.

A regression test now preserves this known limitation explicitly. It does not encode the rank as a correct linguistic decision.

## Independent endpoint evidence (run on commit 811e3e5)

The enumerator now reports four separate endpoint-match rates over all optimal LCS alignments. They are not added, multiplied, weighted, or collapsed into a composite boundary score.

| Hypothesis | Candidate-left | Candidate-right | Target-left | Target-right |
|---|---:|---:|---:|---:|
| Context transfer: 云舟 | 1.0 | 1.0 | 1.0 | 1.0 |
| Context-long expected 青石桥 | 1.0 | 1.0 | 1.0 | 1.0 |
| Insertion expected 青石新桥 | 1.0 | 1.0 | 1.0 | 1.0 |
| Deletion expected 青桥 | 1.0 | 1.0 | 1.0 | 1.0 |
| Substitution expected 青石梁 | 1.0 | 0.0 | 1.0 | 0.0 |
| Substitution short subspan 青石 | 1.0 | 0.0 | 1.0 | 1.0 |

This decomposition exposes an important distinction: in the substitution case, the short exact shared span is anchored at both target endpoints, while the full expected span has an unmatched target-right endpoint. Candidate-right support is absent for both because the final candidate symbol (桥) is not matched in the target. Thus endpoint evidence explains *why* the short span can look locally cleaner; it does not establish that the short span is the correct linguistic unit. The signals remain descriptive evidence, not a decision rule.

The feature and report changes were exercised by the SEG-11 workflow on commit `811e3e50e5f164f317a73dcc20ede3b851db9e3e`; the artifact contains all 17 hypotheses and the four endpoint fields. The subsequent report-formatting commit is `d13cb32e0c5cbc945833b1d26a3bee57c5d452c4`.

## Interpretation and limits

The enumerator uses longest-common-subsequence alignments to expose possible correspondences after insertion, deletion, or substitution. Inspection ordering uses `2 * LCS / (candidate length + target-span length)`; tied scores share a dense rank. This ordering is non-destructive: all hypotheses remain in output and no best match is selected.

The fixture is small and project-authored. It cannot establish morphology, semantic identity, wordhood, natural-language validity, human agreement, or generalization. No natural-language corpus was downloaded. P2 remains blocked.
