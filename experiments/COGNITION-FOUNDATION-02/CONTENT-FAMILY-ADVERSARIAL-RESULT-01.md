# COGNITION-FOUNDATION-02 — Content-family adversarial result 01

Date: 2026-12-04

## Execution evidence

Dedicated workflow run **47294469507** passed on commit `1ff2510a0ccded24224faa29690e11c4bdb50d88`. The adversarial evaluator test and experiment both completed successfully.

## Results

| Failure mode | Observed result | Meaning |
|---|---|---|
| Shared-template false merge | Two unrelated template records merged into 1 family; candidate `common` was filtered | Surface overlap can reject independent evidence |
| Low-overlap paraphrase miss | Evaluator-related paraphrases remained 2 families | Character shingles do not detect semantic equivalence |
| Transitive chain | A-B and B-C connected all three records into 1 family; candidate `common` was filtered | Connected-component closure can over-merge distant endpoints |

The test is considered passed because the expected failure modes were reproduced and recorded—not because the algorithm solved them.

## Research decision

A single character-similarity score cannot represent all of:
- exact or near-duplicate content;
- shared template or source-family dependence;
- semantic equivalence hypotheses;
- authenticated source provenance.

These must remain separate evidence dimensions. Do not tune a single threshold and call it source independence.
