# NCA Learning Persistence Bridge v0.1

## Scope

`nca/learning_persistence.py` connects the bounded numeric Learning Cycle to
the existing KnowledgeArchive and AppendOnlyLearningLedger. It persists:

- the raw structured observation set as a content-addressed object and a
  validated `source` knowledge record;
- one validated `claim` record per candidate, including the candidate spec,
  complete ordered revision projection, and replayable revision events;
- one `learning_event` record linking the source and candidate claims;
- one append-only ledger event containing the archive blob digests and a
  digest of the candidate ledger snapshot.

The candidate claim lifecycle remains `UNDER_REVIEW`; its truth status is
explicitly `NOT_ESTABLISHED`. Local prediction matches/challenges are not
proof of truth.

## Recovery

The focused test suite also verifies that a source record cannot be restored as a candidate claim.

`restore_candidate_ledger()` loads the candidate claim records, restores the
CandidateRevisionLedger from the archived event stream, and compares the
replayed revision history against each archived projection. It preserves
global event ordering across candidates and rejects gaps, duplicate event IDs,
malformed snapshots, or replay mismatches.

## Idempotency

Persistence uses `learning-cycle:<session_id>` as its ledger operation ID.
A retry with the same session ID and identical source/snapshot digests returns
the original archive records and ledger event. Reusing the session ID with
different learning content is rejected.

## Atomicity and trust limits

The archive and JSONL ledger are separate local reference stores. Writes across
them are not one atomic transaction. Archive objects/records are immutable and
content-addressed; if the process stops after archive writes but before the
ledger append, unreferenced immutable records may remain. A retry can complete
the ledger append. The ledger adapter assumes a single writer and does not
provide distributed locking, cloud authority, authenticated actors, or
multi-host compare-and-swap.

This is not a production cloud persistence service. A Coordinator-backed
transactional outbox or equivalent commit protocol remains required for
multi-worker production operation.
