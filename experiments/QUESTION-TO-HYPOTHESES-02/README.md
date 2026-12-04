# QUESTION-TO-HYPOTHESES-02

## Objective

Test whether NCA can produce multiple candidate explanations from article observations without receiving the candidate hypotheses from the caller.

## Bounded grammar

The first generator uses only two explicit structural relation families over exact local character contexts:

- LEFT_TO_RIGHT: one exact left-context anchor is paired with exactly one observed right-context value.
- RIGHT_TO_LEFT: one exact right-context anchor is paired with exactly one observed left-context value.

Each emitted candidate includes its exact context IDs, deterministic ID, scope, and a prediction for future occurrences under the same observation protocol. If an anchor has multiple observed outcomes, the pattern is rejected and preserved with the counterexample context IDs. No candidate is selected as a winner.

The grammar is intentionally finite and designer-defined. The system generates instances from observed evidence; it does not invent an unrestricted theory language.

## Unknown and interpretation

If no local regularity is supported, output UNKNOWN. If a future anchor occurrence is absent, that is UNKNOWN, not falsification. An observed incompatible pairing can challenge only the exact scoped rule.

These are character-context regularities, not word senses, grammar, causality, truth, or semantic understanding.

## Reproduction

```bash
PYTHONPATH=. python -m unittest tests.test_structural_hypothesis_generation -v
PYTHONPATH=. python experiments/run_question_to_hypotheses_02.py
```

All failed tests and negative outcomes must be archived separately.
