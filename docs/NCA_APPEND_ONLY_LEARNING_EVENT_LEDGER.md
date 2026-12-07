# NCA Append-only Learning Event Ledger

Status: local single-writer reference implementation. This is not a production
coordinator, distributed consensus protocol, trusted timestamp service, or
authenticated audit log.

## Event envelope

Each event contains a schema/version, stable event ID, idempotency operation ID,
strictly increasing sequence, previous event digest, event type, occurrence
timestamp, actor declaration, payload, and event digest. The digest is SHA-256
over the canonical JSON envelope with event_digest omitted. The byte profile is
the NCA Python reference profile (UTF-8, sorted keys, compact separators,
Unicode preserved, non-finite numbers forbidden); it is not RFC 8785/JCS.

## Invariants

1. Sequence begins at 1 and increments by exactly one.
2. The first previous digest is the all-zero SHA-256 genesis marker.
3. Every later previous digest equals the preceding event digest.
4. Every event digest is recomputed during reads and chain validation.
5. An operation ID may appear once. Retrying the same operation and payload
   returns the original event; reusing the ID for different intent is rejected.
6. Events are appended; the adapter exposes no update/delete operation.
7. A truncated final line is an error, never silently discarded or repaired.

## Explicit limitations

The JSONL adapter assumes a single writer. It does not coordinate multiple
processes or machines, provide compare-and-swap, protect against privileged
file rewriting, authenticate actor identity, establish trusted time, or prove
that payload claims are true. A hash chain detects accidental or unsophisticated
mutation only when the expected head is anchored independently. Concurrent
writers require a remote coordinator with documented atomicity and
idempotency semantics; GitHub/Gitee push is not that coordinator.

## Next integration step

Persist NCA learning outputs as immutable knowledge records, then append an
event referencing their IDs/digests. Build snapshot projections by replaying
the validated event stream to a specified head. Keep model-generated proposals
as candidates until evidence review changes their lifecycle state.
