# COGNITION-FOUNDATION-06 RESULT-01

- Tested exact HEAD: `50b11e29fde45a4a72b2a0043a64429fdcfc4e3f`
- Push workflow: `47310551742`
- Job: `adversarial-induction`
- Focused tests: 5/5 passed.
- End-to-end adversarial runner: passed all scenario assertions.

## Measured outcomes

| Scenario | Candidates | Coverage | Accuracy when covered | Observation |
|---|---:|---:|---:|---|
| Shifted parity inputs 7, 9, 11, 12 | 2 | 1.000 | 0.625 | Full prediction coverage did not imply reliable accuracy |
| Out-of-grammar output C at input 3 | 2 | 1.000 | 0.000 | Both candidates predicted within A/B grammar; both were wrong |
| Unobserved input partition at input 3 | 2 | 0.000 | 0.000 | Every rule returned unknown; no guessing |
| One contradictory label (4→B instead of 4→A) | 0 | n/a | n/a | Exact-fit candidate set collapsed from 2 to 0 |

For the shifted parity case there were 8 rule-by-case predictions and 5 correct. For the out-of-grammar case, both rules made a prediction, but neither matched the hidden output C.

## Failure history

The first FOUNDATION-06 push run `47310453595` failed test collection because `nca/induction_evaluation.py` was committed to the default branch instead of the NCA-3.0 research branch. The failure is preserved in `CI-FAILURE-01.md`. The exact evaluator source was copied to the intended branch in commit `6aa1caa620e115e651ef620356e0d523ea3cbed3`; the corrected run above passed.

## Interpretation

FOUNDATION-05 currently has two opposing failure modes:
- it can confidently predict wrong outputs when the target lies outside its fixed grammar;
- it can produce no candidates at all after one contradictory label, because induction requires exact consistency.

Its abstention behavior for unobserved partitions is desirable, but the current implementation does not yet distinguish “no support” from “known false” with a richer uncertainty model.

This is a diagnostic result, not a robustness improvement. No noisy-data learner, probabilistic inference, open-world rule discovery, or natural-language learning was implemented.
