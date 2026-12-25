# Distributional Boundary Learner 01

Status: IMPLEMENTED / CI PENDING

## Research question

Can NCA discover recurring variable-length expression candidates from raw,
unlabeled text using low-compute distributional evidence, without a supplied
dictionary, tokenizer, pretrained model, or human boundary labels?

## Mechanism

- Enumerate substrings of lengths 2–5 from raw observations.
- Estimate internal cohesion with the minimum pointwise mutual information
  across every internal split.
- Estimate left/right contextual flexibility with character-context entropy.
- Rank candidates using cohesion, context entropy, and distinct-observation
  support.
- Preserve every overlapping occurrence as a competing hypothesis.

The score is a ranking heuristic, not a probability or lexical confidence.
The learner does not force a single segmentation and does not infer meaning.

## Required evaluation

Compare against the frozen frequency-only and longest-match baselines on the
same held-out material. Report exact-span and boundary metrics, candidate
coverage, false proposals on unknown cases, and runtime/memory. Keep synthetic
and natural-source results separate. Do not inspect final-held-out labels while
choosing parameters.

## Current boundary

This is a real unsupervised statistical learner over raw strings, but it is
only a candidate-boundary discovery mechanism. It does not yet demonstrate
Chinese lexical segmentation, semantic grounding, sentence understanding, or
normal conversation. Its first test suite checks deterministic behavior,
variable-length recurrence, source offsets, and overlap preservation; CI must
pass before any performance claim.

## First validation result

- Dedicated workflow run: `51740191527` — SUCCESS.
- Focused learner tests: PASS.
- Validation-only runner and aggregate evaluator: PASS.
- Seed: `20261206`; final-heldout remained sealed.

| Metric | Distributional learner | Frequency baseline |
|---|---:|---:|
| Candidate types | 85 | — |
| Predicted spans | 59 | 137 |
| Exact-span precision | 0.237 | 0.117 |
| Exact-span recall | 0.875 | 1.000 |
| Exact-span F1 | 0.373 | 0.209 |
| Boundary precision | 0.390 | 0.226 |
| Boundary recall | 0.958 | 1.000 |
| Boundary F1 | 0.554 | 0.369 |
| Unknown-case false-positive spans | 3 | 11 |

Interpretation:
- The learner substantially reduces over-generation and improves both exact-span and boundary F1 over the frequency-only baseline on this synthetic validation split.
- It still misses 2 of 16 gold spans and produces 45 false-positive spans. It does not recognize the two UNKNOWN cases; its unknown-classification F1 is 0.
- The inventory still contains fragments such as `据整理`, `整理`, and `继续比`. High cohesion alone does not guarantee a valid lexical unit.
- This is an encouraging controlled result, not evidence of natural Chinese competence. No final-heldout or natural-source data was evaluated.

## Next falsifiable hypothesis

A balanced boundary-context term may reduce one-sided fragments: compare the current sum of left/right entropy with a predeclared harmonic-mean context term, while freezing all other parameters. This is a new validation experiment, not a parameter adjustment to be described as confirmatory. Preserve the current result and code unchanged.


## Distributional Boundary Learner 02 — balanced context experiment

Status: IMPLEMENTED / CI PENDING

- Added an explicit `context_entropy_mode` switch: `sum` preserves V1 scoring; `harmonic` uses the harmonic mean of left/right context entropy.
- V1's default remains `sum`; historical V1 metrics and code behavior are preserved.
- The exploratory runner compares `sum64`, `harmonic64`, and the frozen frequency baseline on the same synthetic validation split. Both learner variants use identical parameters and a fixed top-64 candidate budget.
- The harmonic term is designed to penalize one-sided contextual flexibility. It is a ranking heuristic, not a probability or semantic signal.
- Results must be read from the CI artifact. The final-heldout split remains sealed. This comparison is exploratory and must not be presented as confirmatory evidence.
