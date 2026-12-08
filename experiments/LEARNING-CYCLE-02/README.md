# LEARNING-CYCLE-02 — resumable learning execution

## Research question

Can a bounded learning task pause after partial evidence collection, serialize a strict checkpoint, restore in a fresh process, and continue without repeating prior tests or losing evidence?

## Implementation

- `nca/resumable_learning_cycle.py` adds `ResumableLearningCycle`.
- The checkpoint stores schema version, task configuration, declared execution provider, original raw observations, candidate-ledger snapshot, consumed test IDs, and lifecycle state.
- Restore validates exact schema fields, observation hashes, candidate identity, known test IDs, event counts, and agreement between executed tests and ledger events.
- The environment callback is deliberately not serialized. The caller must re-supply the execution provider after restore.
- State transitions are explicit: ACTIVE -> PAUSED -> ACTIVE; exhausted tasks become COMPLETED.

## Experiment

The controlled parity fixture runs one probe, pauses, snapshots, restores, resumes, and compares the final candidate ledger with an uninterrupted run.

## Boundaries

- This is deterministic JSON-compatible checkpoint/replay, not durable storage, distributed consensus, or tamper-proof signing.
- The environment's output remains externally supplied evidence, not independently verified truth.
- The finite numeric hypothesis grammar and parser are unchanged and designer-specified.
- No winner is selected; no open-domain or natural-language capability is claimed.
