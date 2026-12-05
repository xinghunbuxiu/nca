# LEARNING-CYCLE-03 — incremental material ingestion

## Question

When a bounded learner receives new labelled material after forming candidates, can it preserve the original material and candidate identities while appending support/challenge evidence, recording uncovered cases as UNKNOWN, and restoring the complete history deterministically?

## Implementation

- `nca/incremental_learning_cycle.py` adds an append-only material-ingestion layer over the existing finite numeric grammar and candidate revision ledger.
- New observations retain their original IDs, content, source, modality and content hash.
- Every existing candidate is assessed against each new labelled observation. A covered prediction appends SUPPORTS or CHALLENGES through the existing immutable revision ledger.
- An uncovered feature bucket produces a separate UNKNOWN material assessment. It is not converted into a fabricated prediction or a ledger challenge.
- New candidate identities discovered by re-induction are added; existing candidates are never replaced or deleted.
- Duplicate identical observation IDs are idempotent; reuse with different content is rejected.
- Checkpoint restore reconstructs the session by deterministic replay and requires exact snapshot equality.

## Controlled fixture

Initial observations: 1→B, 2→A, 4→A. New materials: 6→A and 3→A. The finite grammar is modulo and single-threshold integer-to-label rules with maximum modulus 3.

## Limits

This is a bounded numeric labelled-data experiment. Labels are supplied by the fixture, not discovered from raw natural language. Candidate induction remains constrained by a designer-defined grammar. SUPPORTS/CHALLENGES compare a prediction to a supplied label; neither proves truth. UNKNOWN means the current candidate has no mapping for that feature bucket. There is no winner selection, probability calibration, neural weight training, distributed persistence, concurrent writer protocol, or autonomous open-domain learning.

## Validation

See `RESULT-01.md` for exact-head CI and experiment outcomes. Failed test or experiment records are retained as separate files and are never overwritten.
