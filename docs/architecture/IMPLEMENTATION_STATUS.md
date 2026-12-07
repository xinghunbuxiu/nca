# NCA Layered Architecture Implementation Status

- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
- Updated: 2026-12-07
- Architecture baseline: ADR-0001 Layered Cognitive Computing Architecture

## Completed in this architecture increment

- [x] Adopted layered architecture: Brain, Capability, Execution, Worker, Coordinator, Knowledge Store, and Workflow.
- [x] Defined placement policy: in-process first; batch where useful; local/remote Worker only when measured benefits or isolation justify it.
- [x] Defined performance measurement dimensions and baseline matrix.
- [x] Added Capability Manifest JSON Schema Draft 2020-12 v0.1.
- [x] Added dependency-free Python Capability manifest validator.
- [x] Added strict JSON duplicate-key and non-finite-number rejection for manifest ingestion.
- [x] Added focused Capability contract tests, including JSON Schema parity checks.
- [x] Added CI steps for learning-event ledger, Capability contract, and Execution Trace tests plus their JSON Schema checks.
- [x] Documented Capability v0.1 semantics and explicit non-goals.
- [x] Added Execution Envelope JSON Schema Draft 2020-12 v0.1.
- [x] Added dependency-free Execution Envelope validator, strict JSON ingestion, lifecycle invariants, and focused tests.
- [x] Documented Execution Trace v0.1 semantics and explicit non-goals.
- [x] Added thread-safe in-memory Capability Registry with immutable version registration and explicit lifecycle.
- [x] Added Capability Registry lifecycle, duplicate-version, detached-read, and concurrency tests.
- [x] Added version-pinned Capability dependency DAG validation and deterministic topological ordering.
- [x] Added optional exact-version ACTIVE registry check during DAG compilation.
- [x] Added deterministic topological ordering and cycle/unknown-dependency validation tests.
- [x] Added DAG tests to the CI workflow.
- [x] Documented Capability Registry and dependency graph performance/limitations.

## Validation status

- Existing observed workflow run #47747327008:
  - knowledge-record tests: passed;
  - knowledge JSON Schema tests: passed;
  - archive tests: passed;
  - Node reference job: passed;
  - Python job: failed at the separate SEG-11 test `test_concurrent_revocation_and_release_have_one_linearized_order`, because the test accesses missing `FakeAnchorService.decision_log`.
- The learning-event ledger tests were not included in that run.
- Workflow run #383 (ID `47778533610`) completed: Node reference job passed; Python reference job failed at the learning-event ledger test `test_duplicate_operation_id_in_chain_is_rejected`. The validator reported `duplicate event_id` before the more specific `duplicate operation_id` expected by the test. Knowledge record (20), knowledge Schema (6), and archive (17) tests passed in that run. Capability, Registry, and Execution Trace steps were skipped because the earlier ledger step failed.
- Corrected duplicate-identity validation order in commit `59839ae`; the fix has not yet been confirmed by a subsequent CI run.
- DAG tests were added after run #383 started and were not covered by it. Capability, Registry, Execution Trace, and DAG tests remain **pending remote CI**.
- No local checkout was available in this execution context; no local test result is claimed.

## Not implemented yet

- [x] Capability registry and version/status lifecycle (in-memory reference implementation; durable coordination pending).
- [x] Execution Envelope schema and validator (v0.1 reference implementation; CI pending).
- [ ] Persistent execution trace/event linkage and parent-child lineage (envelope references are defined; ledger integration and queryable lineage are not implemented).
- [x] Capability dependency graph and DAG cycle validation (structural compiler; execution scheduler pending).
- [ ] Cognitive State Machine with bounded feedback, retry, backtrack, and stop semantics.
- [ ] In-process registry/dispatcher.
- [ ] Benchmark harness and first B0/B1 measurements.
- [ ] Local Worker process adapter.
- [ ] Remote Worker protocol.
- [ ] Coordinator with production atomicity, idempotency, leases, and authoritative heads.
- [ ] Remote content-addressed object storage and multi-host recovery.

## Architectural guardrails

- A Capability is a logical contract, not a process or machine.
- A Worker is an execution environment and may host multiple Capabilities.
- No network hop is introduced merely to enforce modularity.
- The Brain owns cognitive decisions; the Coordinator owns distributed coordination.
- DAG represents task dependencies; the Cognitive State Machine owns feedback loops.
- Existing knowledge archive and learning ledger remain persistence primitives; do not rewrite them as part of Capability work.
- GitHub/Gitee are versioned collaboration and replication nodes, not distributed transaction coordinators.
- No claim of general intelligence, production distributed execution, or validated performance gain follows from schema/architecture work alone.
