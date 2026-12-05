# SEGMENTATION-02 Candidate Evidence Diagnostics 01

Date: 2026-12-05
Classification: PUBLIC-TEXT-ONLY DIAGNOSTIC
Final held-out: SEALED_NOT_EVALUATED

## Execution

- Workflow run: 47476682234
- Job: 145537688690
- Exact commit: 90b25a38f26229292091dd0489484054f51965ff
- Workflow completed successfully, including the validation-only baseline and candidate threshold sweep.
- The diagnostic inspected candidate statistics and candidate occurrences in public validation text only. It did not read hidden validation spans or final-heldout labels.

## Evidence observations

The frozen candidate discovery 01 method produced 13 candidate surfaces. Selected evidence:

| Candidate | Length | Train occurrences | Distinct observations | Left / right context diversity | Score |
|---|---:|---:|---:|---:|---:|
| 风 | 1 | 18 | 17 | 6 / 9 | 103.27 |
| 海 | 1 | 18 | 16 | 6 / 6 | 96.93 |
| 山 | 1 | 18 | 15 | 11 / 6 | 91.39 |
| 山海 | 2 | 13 | 12 | 11 / 6 | 73.44 |
| 海风 | 2 | 13 | 12 | 6 / 9 | 73.36 |
| 山海风 | 3 | 8 | 8 | 6 / 8 | 49.46 |
| 远方星河岸 | 5 | 6 | 6 | 6 / 6 | 37.35 |
| 青石桥 | 3 | 6 | 6 | 6 / 5 | 31.27 |
| 风铃 | 2 | 6 | 6 | 6 / 5 | 31.27 |
| 云杉林间 | 4 | 6 | 6 | 5 / 5 | 31.19 |
| 复核 | 2 | 10 | 10 | 2 / 4 | 20.77 |
| 记 | 1 | 9 | 9 | 2 / 6 | 18.91 |
| 材料 | 2 | 10 | 8 | 2 / 6 | 16.92 |

Single-codepoint fragments 风, 海, and 山 receive higher scores than several longer expressions. 风 is contained in 海风, 山海风, and 风铃; 海 is contained in 山海, 海风, and 山海风; 山 is contained in 山海 and 山海风. The current score is therefore primarily a repetition/context-diversity score, not a reliable estimate of lexical unit validity.

Context fragments such as 复核, 记, and 材料 also satisfy candidate criteria. 复核 and 材料 had zero occurrences in validation text; 记 had two. Candidate inventory precision cannot be inferred solely from validation prediction counts.

## Decision

- Do not treat candidate score as lexical confidence.
- Do not force overlapping candidates into one non-overlapping segmentation at discovery time.
- Preserve candidate evidence and overlap relations as competing hypotheses.
- Evaluate candidate inventory discovery separately from occurrence segmentation and UNKNOWN classification.
- Require independent contextual or interaction evidence before resolving an ambiguous candidate into a committed expression.

This diagnostic is not a learning result and does not access hidden gold labels.
