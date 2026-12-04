# LEARNING-CYCLE-02 — RESULT-01

Status: implementation committed; CI validation pending.

## Controlled experiment design

- Training observations: 1 -> B, 2 -> A, 4 -> A.
- Candidate grammar: finite modulo and single-threshold numeric rules.
- Environment: experiment-owned synthetic parity function.
- Run one discriminating test, pause, serialize checkpoint, restore, resume remaining budget.
- Compare executed test IDs and full candidate-ledger snapshot against an uninterrupted control run.

## Required invariants

1. The checkpoint preserves original observations and their hashes.
2. The restored ledger preserves all prior candidate revisions.
3. A paused cycle cannot execute until explicitly resumed.
4. Restored execution does not repeat previously consumed test IDs.
5. Final resumed and uninterrupted ledgers are identical.
6. No candidate is selected as winner and no truth verification is claimed.

Exact CI run IDs and final results will be appended after the exact branch HEAD workflows complete.
