# NCA Execution Trace Contract v0.1

Status: Initial schema, dependency-free validator, and focused tests implemented; remote CI validation pending.

## 1. Purpose

An Execution Envelope records one attempt to run one versioned Capability. It provides trace lineage and immutable object references without embedding source material or derived payloads.

The same envelope semantics apply whether the Capability runs in-process, in a local Worker process, or on a remote Worker. Worker placement is metadata, not part of the Capability's logical identity.

## 2. Files

- `schemas/nca-execution-envelope.schema.json`: JSON Schema Draft 2020-12.
- `nca/execution_trace.py`: strict validator and JSON ingestion helper.
- `tests/test_execution_trace.py`: focused structural, lifecycle, timestamp, reference, and schema tests.
- CI workflow: runs execution trace tests and checks the schema.

## 3. Required trace identity

Each envelope identifies:
- `execution_id`: unique execution attempt;
- `trace_id`: end-to-end correlation across related executions;
- `capability_id`, `capability_version`, `contract_version`: exact logical capability and contract;
- optional `worker_id`, `workflow_id`, `parent_execution_id`, and `attempt`;
- input/output immutable object references and configuration digest;
- event-ledger references;
- creation/start/finish times and terminal status;
- optional structured error and resource/performance metrics.

Large inputs and outputs are referenced by object ID and SHA-256 digest. The envelope does not copy the underlying content.

## 4. Lifecycle invariants

- `QUEUED`: no start or finish timestamp.
- `RUNNING`: requires start time and forbids finish time.
- Terminal statuses (`SUCCEEDED`, `FAILED`, `CANCELLED`, `REJECTED`, `TIMED_OUT`) require a finish time.
- `FAILED`, `REJECTED`, and `TIMED_OUT` require structured error details.
- Error details are not accepted on a successful execution.
- Start cannot precede creation; finish cannot precede start.
- An execution cannot name itself as its parent.
- Duplicate object references and duplicate event IDs are rejected.
- Timestamps must include a timezone offset.
- Boolean values are not accepted as integer metrics.

The Python validator enforces these cross-field invariants in addition to the structural JSON Schema. JSON Schema format annotations alone are not treated as a trusted timestamp validator.

## 5. Trace and event history relationship

The envelope is a trace projection for one execution. It is not a replacement for the append-only learning event ledger. The event ledger preserves ordered events; the envelope references relevant event IDs/digests. A future integration must append lifecycle events and update projections under explicit idempotency and coordinator semantics.

The envelope itself is not signed and does not establish trusted time, worker identity, actor authenticity, or source truth. Those guarantees require separately provisioned trust roots and an authoritative anchor.

## 6. Explicit non-goals

v0.1 does not implement:
- a persistent execution database or trace query service;
- a parent/child graph store or cycle detector;
- a Worker scheduler, queue, lease, or retry engine;
- event-ledger append transactions or external anchoring;
- signature verification or trusted timestamps;
- distributed execution or production Coordinator guarantees.

These are separate implementation stages.
