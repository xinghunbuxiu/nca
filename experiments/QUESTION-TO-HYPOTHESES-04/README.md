# QUESTION-TO-HYPOTHESES-04 — cross-expression robustness diagnostic

## Purpose

Measure how the current exact character-context grammar behaves when held-out
articles preserve the target substring but alter punctuation, spacing, or a
nearby modifier.

## Frozen training

Two training observations produce structural hypotheses for the surface
candidate `苹果`. The hypothesis set is frozen before any variant is evaluated.

## Held-out conditions

- exact surface replication
- punctuation insertion
- whitespace insertion
- an added modifier adjacent to the candidate

## Expected interpretation

Exact anchors may support a hypothesis. Changed anchors should remain UNKNOWN
when the declared anchor is absent. They must not be called semantic challenges:
the evaluator has not established semantic equivalence between the variants.

This is deliberately a limitation diagnostic, not a semantic-learning success.
The experiment tests whether the current system can honestly report its
out-of-scope cases without inventing transfer.


## Modifier-shift nuance

An added modifier does not necessarily make every rule UNKNOWN. If one side's exact anchor remains unchanged, that directional rule can still be tested; a changed opposite context is a CHALLENGE to that narrowly scoped structural mapping. Other directional rules whose anchors no longer occur remain UNKNOWN. Neither result says anything about semantic equivalence or meaning.
