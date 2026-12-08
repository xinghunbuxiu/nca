# NCA Capability Contract v0.1

Status: Initial versioned contract and dependency-free Python validator implemented; remote CI validation pending.

## 1. Purpose

A Capability is a versioned logical responsibility in NCA. It is not inherently a process, service, container, Worker, machine, or model. Multiple functions may belong to one Capability. A Capability may run in-process today and through a Worker adapter later without changing its semantic contract.

The manifest describes what a capability accepts, produces, requires, and is allowed to do. It does not load or execute its declared entrypoint.

## 2. Files

- `schemas/nca-capability-manifest.schema.json`: JSON Schema Draft 2020-12 structural contract.
- `nca/capability_contract.py`: dependency-free strict reference validator and duplicate-key/non-finite JSON rejection.
- `tests/test_capability_contract.py`: focused validation tests.
- CI workflow: validates the Python contract tests and checks the JSON Schema itself.

## 3. Manifest fields

| Field | Meaning |
|---|---|
| `schema`, `schema_version` | Fixed envelope identifier and schema version |
| `capability_id` | Stable lowercase logical identity |
| `capability_type` | Capability family, e.g. retrieval, learning, evaluation |
| `version` | Capability implementation/behavior version (SemVer) |
| `contract_version` | Input/output contract version (SemVer) |
| `title`, `description`, `tags` | Human-readable discovery metadata |
| `inputs`, `outputs` | Schema references and optional media types |
| `execution` | Determinism, side-effect class, retry safety, default timeout |
| `resources` | Memory, optional CPU, parallelism, optional GPU requirement |
| `security` | Data classification, network access, filesystem access |
| `runtime` | Language/runtime range and declared `module:callable` entrypoint |

## 4. Important semantics

- `capability_id` remains stable across compatible versions; `version` changes when behavior/implementation changes.
- `contract_version` changes when the input/output contract changes incompatibly.
- Schema references are declarations; v0.1 does not fetch arbitrary URLs or resolve schemas automatically.
- `determinism` is a declared property, not proof. Tests must establish the actual behavior.
- `side_effects` and `retry_safety` are separate. Non-idempotent writes cannot claim retry safety without an idempotency-key contract.
- Resource values are limits/requirements, not reservations or guarantees.
- Security fields are policy declarations, not a sandbox. Runtime enforcement must be implemented separately.
- The entrypoint is metadata only. The validator never imports it, executes it, or trusts it.
- A manifest has no signature or trust level in v0.1. Registration/activation authorization is a later registry concern.

## 5. Placement independence

The manifest deliberately contains no mandatory `worker_id`, host, queue, network address, or deployment mode. Those are runtime placement decisions. The same capability contract can be invoked directly or dispatched to a Worker.

Do not create a remote boundary for every capability. Keep small hot-path operations in-process; use batch execution, local Workers, remote Workers, or sandboxes only when measurements or isolation requirements justify them.

## 6. Explicit non-goals

v0.1 does not implement:
- a Capability registry or discovery server;
- dependency graph resolution or cycle validation;
- runtime loading/plugin installation;
- process/remote Worker dispatch;
- authentication, signatures, capability authorization or sandbox enforcement;
- execution envelopes, traces, retries, leases, or Coordinator semantics;
- automatic performance scheduling.

These are separate stages and must not be implied by manifest validation.
