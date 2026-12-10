# IMPLEMENTATION-23 — Immutable decision-session snapshot and creation record

## Status

- IMPLEMENTED: canonical immutable input snapshot value object.
- IMPLEMENTED: SHA-256 digest over session identity, task identity, complete input payload, and pinned component versions.
- IMPLEMENTED: strict required/extra field rejection, finite canonical JSON enforcement, payload integrity verification, and detached read projections.
- IMPLEMENTED: idempotent `DECISION_SESSION_CREATED` append to the learning event ledger.
- IMPLEMENTED: snapshot reload from the creation event with digest verification.
- TESTS ADDED: caller-mutation isolation, key-order-independent digest, changed-input digest, tamper detection, schema boundary, non-finite number rejection, event payload projection, durable reload, idempotent creation, conflicting session reuse, missing-session rejection, and persisted digest mismatch.
- NOT IMPLEMENTED: stage-event persistence tied to the snapshot digest, recovery projection, or continuation after restart.
- REAL-BACKEND-VERIFIED: no production search/LLM provider is connected.

## Design

`DecisionSessionSnapshot` stores canonical JSON as immutable bytes rather than retaining caller-owned dictionaries. The digest covers schema version, session ID, task ID, all task input fields, and the component/policy version map.

The required input envelope captures criteria, initial assessments and evidence lineage, learning targets, gap requirements, action catalog, available permissions, budget and unit, maximum action count, and claim proposals.

Read methods validate the digest and return newly decoded objects. Mutating a returned object cannot mutate the snapshot. Reordered JSON object keys produce the same digest; changed values, identities, or component versions produce a different digest.

`persist_decision_session_snapshot` writes one `DECISION_SESSION_CREATED` event to the append-only ledger. Repeating identical content is idempotent. Reusing a session ID with changed content or actor is rejected. `load_decision_session_snapshot` rebuilds the snapshot from the ledger event and verifies the digest before returning it.

## Deliberate boundary

This is a deterministic snapshot and session-creation persistence primitive, not a security signature, actor authentication mechanism, or resume engine. It does not yet validate the domain semantics of every nested criterion/action object. That validation remains with the existing domain constructors and decision-cycle boundary.

Existing stage events are not yet required to reference the snapshot digest, and the existing recovery classifier has not yet been changed to require a session-creation event. Those are the next integration steps. No cross-process continuation is claimed.


# IMPLEMENTATION-24 — Bind decision-stage events to immutable session inputs

## Status

- IMPLEMENTED: a stage-event writer requires an existing, valid `DECISION_SESSION_CREATED` record.
- IMPLEMENTED: session creation must precede all stage events in the global ledger.
- IMPLEMENTED: every `LEARNING_DECISION_STAGE` payload includes the immutable session `input_digest`.
- IMPLEMENTED: recovery requires exactly one valid session snapshot and verifies every stage event digest against it.
- IMPLEMENTED: recovery rejects stage events that predate session creation, digest mismatches, malformed payload schemas, sequence gaps, unknown event types, and invalid action transition order.
- TESTS ADDED: snapshot prerequisite, digest binding, interrupted action classification, observed action review-pending classification, writer reopen refusal, digest mismatch, sequence gaps, unknown event types, and invalid transition order.
- NOT IMPLEMENTED: full stage result payloads, artifact archive restoration, review-result reconstruction, or cycle continuation after restart.
- REAL-BACKEND-VERIFIED: no production search/LLM provider is connected.

## Invariants

A decision session has one immutable creation event. Its canonical snapshot digest covers task identity, task inputs, and pinned component/policy versions. The stage writer loads that snapshot before accepting events. The digest is copied into each stage event and checked during recovery.

The session creation event must occur earlier in the append-only ledger than every stage event for that session. This prevents a later snapshot from being attached retroactively to an earlier event stream.

The global event ledger hash chain remains the integrity mechanism for stored event bytes. The session digest provides task-input binding; it is not an actor signature, proof of evaluator correctness, or distributed transaction.

## Compatibility boundary

Existing write-ahead event streams created without a session snapshot are not silently adopted. The writer and recovery inspector fail closed. Existing completed report persistence remains a separate report record and is not converted into a resumable session.

## Remaining work

The event payload still contains the legacy `details` summary. The next change must replace lossy stage summaries with typed, versioned stage-result payloads and durable artifact references. Until that is complete, recovery only classifies interruption states; it does not reconstruct observations or reviews and does not resume execution.
