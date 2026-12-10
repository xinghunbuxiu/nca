# IMPLEMENTATION-23 — Immutable decision-session snapshot

## Status

- IMPLEMENTED: canonical immutable input snapshot value object.
- IMPLEMENTED: SHA-256 digest over session identity, task identity, complete input payload, and pinned component versions.
- IMPLEMENTED: strict required/extra field rejection, finite canonical JSON enforcement, payload integrity verification, and detached read projections.
- TESTS ADDED: caller-mutation isolation, key-order-independent digest, changed-input digest, tamper detection, schema boundary, non-finite number rejection, and event payload projection.
- NOT IMPLEMENTED: writing the snapshot as the first session event, stage-event persistence, recovery projection, or continuation after restart.
- REAL-BACKEND-VERIFIED: no production search/LLM provider is connected.

## Design

`DecisionSessionSnapshot` stores canonical JSON as immutable bytes rather than retaining caller-owned dictionaries. The digest covers:

- schema version;
- session ID and task ID;
- all task input fields;
- component and policy version map.

The required input envelope captures criteria, initial assessments and evidence lineage, learning targets, gap requirements, action catalog, available permissions, budget and unit, maximum action count, and claim proposals.

Read methods validate the digest and return newly decoded objects. Mutating a returned object cannot mutate the snapshot. Reordered JSON object keys produce the same digest; changed values, identities, or component versions produce a different digest.

## Deliberate boundary

This is a deterministic snapshot primitive, not a security signature, actor authentication mechanism, event ledger, or resume engine. It does not yet validate the domain semantics of every nested criterion/action object. That validation remains with the existing domain constructors and decision-cycle boundary.

The next implementation step is to persist exactly one `DECISION_SESSION_CREATED` event containing `to_event_payload()`, reject conflicting session creation, and make subsequent stage events reference this immutable digest. Only after that should recovery reconstruct a running session.
