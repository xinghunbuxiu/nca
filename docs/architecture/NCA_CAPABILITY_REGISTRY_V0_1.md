# NCA Capability Registry v0.1

Status: Process-local reference registry implemented. Remote CI validation pending.

## 1. Responsibility

The registry stores and discovers versioned Capability manifests and tracks their lifecycle. It does not schedule work, execute entrypoints, authorize users, verify signatures, or coordinate multiple machines.

A registry key is the pair `(capability_id, version)`. Multiple versions of the same capability can coexist. A given version is immutable after registration: re-registering identical content is idempotent; reusing the same key with different content is rejected.

## 2. Lifecycle

Allowed transitions:

| Current status | Allowed next status |
|---|---|
| DRAFT | QUALIFIED, DISABLED |
| QUALIFIED | ACTIVE, DISABLED |
| ACTIVE | DEPRECATED, DISABLED |
| DEPRECATED | DISABLED |
| DISABLED | none |

Registration always starts at DRAFT. This prevents callers from skipping qualification. The registry does not itself determine whether qualification evidence is sufficient; a future qualification policy and authorized approval mechanism must enforce that.

## 3. Implementation

- `nca/capability_registry.py`: standard-library-only, thread-safe in-memory registry.
- `tests/test_capability_registry.py`: lifecycle, immutable-version, duplicate-registration, detached-read, event-order, and concurrent-registration tests.
- CI runs the registry test module.

The registry uses an in-process reentrant lock and dictionary index for low-overhead lookup. Returned manifests are deep copies so callers cannot mutate stored entries. A small in-memory event list records registration and lifecycle changes in sequence.

Manifest digest is generated using the current NCA Python reference JSON encoding (sorted keys, compact separators, UTF-8, no non-finite values). It is not RFC 8785/JCS and is not a signature.

## 4. Performance and scaling boundary

This implementation is intended for a single process and small/medium manifest catalogs. Lookup is expected O(1) average by exact capability/version key; listing is O(n) plus sorting. Registration and lifecycle transitions are serialized by a process-local lock.

No performance numbers are claimed until benchmarked. For a single process, this is preferable to adding a database or network hop for every capability lookup. A future persistent adapter should load a validated immutable snapshot and keep a read-optimized in-memory index, with mutations committed through an authoritative store. Remote registry calls should not sit on the hot path of every function invocation.

## 5. Explicit limitations

- State and event history are lost when the process exits.
- No cross-process or multi-host consistency.
- No compare-and-swap against an external authoritative head.
- No authentication, authorization, signatures, trust levels, or signed qualification receipts.
- No automatic semantic-version ordering or "latest" resolution; callers must request an exact version.
- No dependency graph, capability discovery protocol, scheduler, or dispatcher.
- The in-memory event list is diagnostic state, not an append-only durable audit ledger.

Do not use this adapter as a production multi-host source of truth. It is the first implementation boundary for the later persistent and distributed registry adapters.
