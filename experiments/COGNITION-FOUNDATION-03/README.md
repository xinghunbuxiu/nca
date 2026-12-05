# COGNITION-FOUNDATION-03 — Competing hypotheses and discriminating evidence

Status: minimal data-model implementation; no autonomous hypothesis generation or test selection claim.

## Research question

When one observation supports multiple explanations, can NCA preserve the alternatives, their predictions, scope, and subsequent supporting/challenging/limiting evidence without prematurely collapsing them into one answer?

## Implemented boundary

`nca/hypotheses.py` adds:
- `Hypothesis`: question grouping, claim, predicted observable outcome, scope, and candidate-only status.
- `HypothesisEvidence`: link to an existing hypothesis and observation, with relation SUPPORTS, CHALLENGES, or LIMITS.
- `HypothesisRecord`: append-only storage, idempotent exact retries, conflicting-ID rejection, reference validation, query by question/hypothesis, and strict snapshot/restore.

Multiple hypotheses may share a question ID. Support and challenge evidence may coexist. The implementation does not score, rank, select, verify, or withdraw hypotheses. It does not generate claims or predictions. Inputs are supplied by the caller.

## Tests

`tests/test_hypotheses.py` covers competing alternatives, mixed evidence polarity, missing references, invalid relations, immutable identity, candidate-only status, and snapshot integrity.

## Explicit non-claims

- No natural-language interpretation.
- No automatic hypothesis generation.
- No probability or confidence estimation.
- No autonomous active-test selection.
- No truth verification or promotion.
- No claim that evidence records alone constitute understanding.

## Next experiment

Build a small controlled environment where two candidate hypotheses make different observable predictions. Give the learner only initial observations and a finite test budget. Measure whether a proposed test actually separates the hypotheses, whether it selects useful observations rather than repeating known evidence, and whether the final report preserves unresolved ambiguity.


## Second increment: discriminating test ranking

`nca/active_testing.py` adds a deterministic ranking function for caller-supplied test proposals. Each proposal must declare one predicted outcome for every competing hypothesis in the same question. The selector ranks proposals by the proportion of hypothesis pairs that predict different outcomes, then by the number of distinct predicted outcomes, with test ID as deterministic tie-breaker. Previously used test IDs can be excluded.

Tests: `tests/test_active_testing.py`.

This is not autonomous experiment design: proposals and predictions are supplied by the caller. The ranking only measures disagreement among declared predictions; it does not establish that predictions are correct, that a test is feasible, or that outcomes will be observable. It does not execute a test or update evidence after execution.
