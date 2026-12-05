# SEGMENTATION-02 Candidate Discovery 01 — validation result

Date: 2026-12-05  
Classification: NEGATIVE / INCONCLUSIVE HEURISTIC EXPERIMENT  
Final held-out: SEALED_NOT_EVALUATED

## Question

Does weighted non-overlapping candidate projection improve exact-span segmentation, and can a simple count-based rule identify UNKNOWN observations without rejecting known observations?

## Method

- Candidate induction reused frozen SEGMENTATION-01 candidate discovery 01 parameters: raw substrings of length 1–5; minimum 3 occurrences; minimum 2 distinct observations; left/right context diversity at least 2; maximum 64 candidates.
- Projection used weighted interval scheduling to select a maximum-weight non-overlapping set of candidate spans. Candidate score was the frozen candidate score plus 0.25 × candidate length.
- Abstention was tested independently at minimum selected multi-codepoint span counts 0, 1, 2, 3, and 4.
- Only train and validation public raw text were used. Aggregate evaluation used validation labels in the isolated evaluator. The final-heldout evaluator was not called.

## Exact verification

- CI run: 47476495820
- Job: 145537072971
- Tested commit: 0fef3a96813ba328b9130164a37829cf9b09506c
- 25/25 tests passed.
- Validation fixture/evaluator gate passed.
- Final held-out remained SEALED_NOT_EVALUATED.

## Results

Validation contains 16 gold spans, 24 gold boundaries, 8 known cases, and 2 UNKNOWN cases.

### Candidate projection (same segmentation predictions across abstention thresholds)

| Metric | Result |
|---|---:|
| Candidate count | 13 |
| Predicted spans | 28 |
| Exact span TP / FP | 8 / 20 |
| Exact precision | 0.286 |
| Exact recall | 0.500 |
| Exact F1 | 0.364 |
| Boundary TP / FP | 23 / 17 |
| Boundary precision | 0.575 |
| Boundary recall | 0.958 |
| Boundary F1 | 0.719 |
| UNKNOWN-case false-positive spans | 2 |

Comparison on the same validation split:
- Frozen SEGMENTATION-01 candidate discovery 01: exact F1 0.561; boundary F1 0.738; 41 spans; 3 UNKNOWN false-positive spans.
- Longest-match baseline: exact F1 0.561; boundary F1 0.516; 41 spans; 5 UNKNOWN false-positive spans.

The weighted non-overlap selector reduced emitted spans and UNKNOWN false-positive spans, but it lost half the true spans and materially reduced exact-span F1. It is not accepted as an improvement.

### Abstention threshold trade-off

| Minimum selected multi-codepoint spans | Abstained cases | UNKNOWN TP / FP | UNKNOWN precision / recall / F1 | Known coverage | False known abstentions |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 / 0 | 0 / 0 / 0 | 8/8 | 0 |
| 1 | 5 | 2 / 3 | 0.400 / 1.000 / 0.571 | 5/8 | 3 |
| 2 | 9 | 2 / 7 | 0.222 / 1.000 / 0.364 | 1/8 | 7 |
| 3 | 10 | 2 / 8 | 0.200 / 1.000 / 0.333 | 0/8 | 8 |
| 4 | 10 | 2 / 8 | 0.200 / 1.000 / 0.333 | 0/8 | 8 |

The simple count threshold can recover both UNKNOWN cases only by rejecting many known cases. It does not provide a useful UNKNOWN decision boundary.

## Interpretation

1. Weighted non-overlap is not a safe default: suppressing overlapping candidates can discard legitimate units when the underlying material permits nested/overlapping expressions.
2. Candidate count is not a reliable uncertainty estimate. It confuses lack of evidence with sparse-but-valid known material.
3. Segmentation quality and UNKNOWN classification remain distinct problems. A method must not gain apparent UNKNOWN recall by rejecting nearly all known cases.
4. The current candidate generator remains statistical substring discovery. No semantics, lexical grounding, natural Chinese segmentation, or autonomous learning has been demonstrated.

## Disposition

- Preserve this negative result unchanged.
- Do not tune against final-heldout.
- Do not merge this selector into the NCA core.
- Next hypothesis should retain overlapping candidate evidence and score candidate boundary support without forcing a single non-overlapping segmentation. UNKNOWN should be treated as a separate calibrated decision with evidence reasons, not a raw count threshold.
