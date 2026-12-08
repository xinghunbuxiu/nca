# COGNITION-FOUNDATION-02 — Content-family adversarial cases

Date: 2026-12-04

## Purpose

Preserve three known failure modes of character-shingle content-family grouping rather than treating a successful near-duplicate fixture as a complete solution.

## Cases

1. **Shared-template false merge** — two unrelated records share a large boilerplate template but have different final payloads. The surface detector groups them, causing a candidate to be filtered despite evaluator-side unrelatedness.
2. **Low-overlap paraphrase miss** — two evaluator-related phrases use different wording and share almost no character shingles. The detector keeps them in separate families because it has no semantic representation.
3. **Transitive chain** — A resembles B, B resembles C, but A does not meet the threshold against C. Connected-component grouping nevertheless places all three in one family.

## Interpretation

These are expected limitations, not successful semantic reasoning. The evaluator labels are never passed to the detector. The experiment passes when the implementation reproduces and records the failure modes as expected.

## Research implication

A single global character-similarity threshold cannot solve source independence. The next research stage must distinguish:
- surface duplicate evidence;
- shared template / source-family evidence;
- semantic equivalence hypotheses;
- authenticated source provenance.

These are separate evidence types and should not be collapsed into one similarity score.


## Result

Dedicated workflow run `47294469507` passed on `1ff2510a0ccded24224faa29690e11c4bdb50d88`. All three intended failure modes were reproduced: shared-template false merge, low-overlap paraphrase miss, and transitive-chain over-merge. See [CONTENT-FAMILY-ADVERSARIAL-RESULT-01.md](CONTENT-FAMILY-ADVERSARIAL-RESULT-01.md).
