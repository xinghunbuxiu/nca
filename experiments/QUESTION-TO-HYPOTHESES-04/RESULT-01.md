# QUESTION-TO-HYPOTHESES-04 — RESULT-01

Status: dedicated Push and PR workflows passed; full NCA CI pending.

## Setup

- Training observations: 2; frozen structural hypotheses: 4.
- Held-out variants were introduced only after generation.
- The evaluator did not mutate the frozen hypothesis set.

## Results

| Held-out condition | SUPPORTS | CHALLENGES | UNKNOWN |
|---|---:|---:|---:|
| Exact expression `甲苹果乙。` | 2 | 0 | 2 |
| Punctuation change `甲，苹果，乙。` | 0 | 0 | 4 |
| Spacing change `甲 苹果 乙。` | 0 | 0 | 4 |
| Added modifier `甲的苹果乙。` | 0 | 1 | 3 |

Interpretation:
- Exact local expression can reproduce two scoped predictions.
- Punctuation and spacing changes make all exact anchors absent, so all results are UNKNOWN rather than fabricated failures.
- With an added modifier, one unchanged right-side anchor remains observable and its opposite-side prediction is challenged; the other three hypotheses are UNKNOWN.
- None of these outcomes says whether the sentences have the same meaning.

## Validation

- Corrected tested HEAD: `398532bdab7639e2919afb344b58a27dc3734e28`
- Initial failure preserved: `CI-FAILURE-01.md` (wrong expectation that modifier shift would make every directional hypothesis UNKNOWN).
- Dedicated Push run: `47359912523` — success, 5/5 tests and controlled diagnostic passed.
- Dedicated PR run: `47359919968` — success.
- Full NCA PR CI run: `47359919917` — in progress at time of recording.

## Conclusion

The current grammar is sensitive to exact surface contexts. It can preserve UNKNOWN and scoped structural challenges, but this experiment provides no evidence of semantic transfer, paraphrase understanding, or open-domain generalization.
