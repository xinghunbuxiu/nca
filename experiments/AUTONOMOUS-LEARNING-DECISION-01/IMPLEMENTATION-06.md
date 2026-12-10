# Implementation 06 — Paired learning-strategy evaluation

Status: IMPLEMENTED as a deterministic paired evaluator over caller-supplied task outcomes.

## Why this stage exists

A strategy change should not be accepted because one run looked better. Baseline and candidate strategies must be compared on the same held-out task IDs, with direct performance, transfer performance, and resource cost kept separate.

## Contract

- Each outcome identifies a strategy version and task, with normalized direct and transfer scores plus measured cost.
- Both strategies must cover exactly the same task set; duplicates and unrelated strategy records are rejected.
- Criteria are supplied by the caller: minimum paired task count, required mean direct gain, required mean transfer gain, and maximum mean cost increase.
- The result preserves per-task deltas, mean deltas, counts of wins, and a conservative recommendation.

## Recommendation semantics

- INSUFFICIENT_EVIDENCE: fewer paired tasks than the declared minimum.
- CANDIDATE_FOR_REVIEW: all declared aggregate criteria are met; this is not automatic promotion.
- RETAIN_BASELINE: both direct and transfer gains fall below their thresholds.
- MIXED_RESULT: some criterion is not met or cost trade-offs conflict.

## Limits

- These are descriptive paired comparisons, not causal proof or statistical significance tests.
- The module does not generate strategies, execute learning tasks, score semantic correctness, or select thresholds.
- Task difficulty, assessment rubric, and score comparability must be controlled by the experiment owner.
- No strategy is activated or promoted automatically. A reviewer must inspect task-level deltas and evidence before policy revision.
