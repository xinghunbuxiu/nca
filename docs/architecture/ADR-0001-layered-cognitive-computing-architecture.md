# ADR-0001: Layered Cognitive Computing Architecture

- Status: Accepted as the NCA architecture baseline; implementation is incremental.
- Date: 2026-12-07
- Scope: NCA cognitive-system architecture and runtime boundaries.
- Supersedes: The assumption that every independently named function must become a deployed Node.
- Does not supersede: Existing knowledge-record, content-addressed archive, learning-event ledger, SEGMENTATION, or evidence-integrity protocols.

## 1. Context

NCA must run on ordinary computers, preserve portable knowledge across replaceable machines, support future distributed workers, and make learning and reasoning auditable. It must avoid requiring a large centralized GPU service or turning every small operation into a network call.

A pure "one function = one Node/service" design creates avoidable scheduling, serialization, IPC/network, deployment, and operational overhead. A single unstructured process, however, makes capability ownership, versioning, replay, and independent scaling difficult.

The architecture therefore separates logical capability boundaries from execution placement.

## 2. Decision

Adopt a **Layered Cognitive Computing Architecture (LCCA)** with these concepts:

1. **Brain** — the cognitive control loop. It interprets a learning objective, selects and orders capabilities, forms/updates hypotheses, evaluates evidence, chooses whether to continue, revise, ask for input, or stop. Brain is not synonymous with a language model or a coordinator.
2. **Capability** — a versioned logical unit of cognitive or supporting responsibility, such as perception, retrieval, learning, reasoning, evaluation, correction, or memory access. A capability may contain many functions and may execute in-process. It is not automatically a process, container, service, or machine.
3. **Execution** — one invocation of a capability, with a durable identity, declared inputs/configuration, output references, status, timing, errors, and trace lineage.
4. **Worker** — a replaceable execution environment (process, host, container, or remote machine) that runs one or more executions. A Worker is not a capability and is not authoritative storage.
5. **Coordinator** — the distributed control-plane component responsible for task claims, leases, idempotency, atomic compare-and-swap, conflict ordering, and release decisions. It does not perform cognition merely by coordinating work.
6. **Knowledge Store** — content-addressed immutable source/derived objects, typed knowledge records, event history, snapshots, and indexes. Authoritative metadata and mutable heads require a service with explicit consistency semantics; Git hosting is not a transactional coordinator.
7. **Workflow** — a DAG for explicit task dependencies combined with a cognitive state machine for loops, branching, retry, revision, and stop conditions. A DAG alone is not the cognition engine.

## 3. Runtime placement policy

Use the least expensive execution boundary that satisfies correctness, isolation, resource, and availability requirements:

- **In-process first** for small, frequent, latency-sensitive transformations and calls that share one trust boundary.
- **Batch/vectorized execution** for large collections and compute-heavy operations where batching amortizes overhead.
- **Local asynchronous Worker** for long-running, cancellable, resource-bounded tasks.
- **Remote Worker** only when parallelism, hardware, isolation, or availability justifies transport and coordination costs.
- **Sandbox** for untrusted code or materials requiring a restricted execution boundary.

No network hop is introduced solely to make a diagram look modular. Capability contracts must remain independent of whether execution is in-process or remote.

## 4. Contracts and traceability

Every Capability version declares:
- stable capability identifier and semantic version;
- contract/schema version;
- purpose and capability type;
- input and output schema references;
- determinism and side-effect classification;
- resource requirements and limits;
- security/data classification;
- compatibility policy and implementation/runtime identity.

Every Execution trace records, where applicable:
- execution ID and correlation/trace ID;
- capability ID and exact version;
- worker ID and runtime/build identity;
- parent execution and workflow/task IDs;
- input object references and digests;
- configuration digest;
- start/end timestamps and terminal status;
- output object references and digests;
- structured error code and bounded diagnostic;
- resource and performance metrics;
- event-ledger references.

Failures, cancellations, rejected proposals, and retries remain traceable. Large payloads are stored by immutable object reference, not copied into every trace record. Trace metadata must not silently contain private source content.

## 5. Cognitive workflow semantics

A workflow DAG expresses dependencies among bounded executions. The Brain owns the higher-level cognitive state machine, including:
- objective and acceptance criteria;
- current hypotheses and uncertainty;
- evidence required to test each hypothesis;
- branch, retry, and backtrack decisions;
- conflict handling and correction proposals;
- stopping, escalation, and human-review conditions.

Cycles are represented as explicit state transitions and bounded iteration policies, not by accepting cycles in the dependency DAG. Every transition is recorded. A model-generated claim remains a candidate until the applicable evidence/review policy promotes it.

## 6. Storage and distribution

- Keep large source material and derived artifacts in content-addressed object storage.
- Keep typed records, provenance, event history, and snapshots portable and versioned.
- Treat local disk as a disposable cache or reference/test adapter, not the sole authority.
- Use GitHub/Gitee for versioned documents, code, reviewed snapshots, mirrors, and collaboration; do not rely on Git push as a multi-writer lock, transaction, or linearizable compare-and-swap service.
- A future Coordinator/Anchor must specify authentication, authorization, atomicity, idempotency, conflict semantics, backup, and recovery.
- Replicate selectively; use lazy fetch, deduplication, cache quotas, compaction, and explicit retention. Do not replicate every raw object to every Worker by default.

## 7. Performance decisions

Performance is measured before choosing deployment boundaries. The reference implementation must compare:
- direct in-process invocation;
- local IPC/Worker invocation;
- remote Worker invocation;
- single-item versus batched invocation;
- inline payload versus immutable object reference;
- cold and warm cache paths.

Measure latency distributions (p50/p95/p99), throughput, CPU, peak memory, bytes serialized/transferred, queue wait, storage I/O, and recovery time. Record machine, OS, runtime, dataset size, payload size, concurrency, cache state, and exact commit.

Do not impose arbitrary universal latency thresholds before a representative baseline exists. First preserve reproducible baseline results; then set workload-specific budgets and regression tolerances. A remote boundary is justified only when its scaling, isolation, or availability benefit outweighs measured overhead.

## 8. Rejected alternatives

### Pure one-Node-per-function / microservice architecture
Rejected as the default because it multiplies process/network boundaries and operational overhead without guaranteeing useful parallelism or traceability.

### Unstructured monolith
Rejected because capability ownership, version compatibility, execution lineage, and future placement cannot be governed reliably.

### Actor model as the top-level architecture
Not selected as the primary conceptual model. Actor/mailbox semantics may be used inside the runtime for stateful concurrent workers, but they do not define cognition, knowledge provenance, or capability contracts by themselves.

### DAG-only workflow engine
Rejected as the whole architecture because cognitive learning requires bounded feedback loops, uncertainty, revision, and explicit stop decisions. DAG remains a task dependency representation.

### Distributed-first execution
Rejected for the initial implementation. It would add network, consensus, and operations complexity before local capability semantics and performance baselines are stable.

## 9. Migration and compatibility

This ADR does not require rewriting existing modules. Existing knowledge records, archive adapter, and learning-event ledger remain separate persistence primitives. They can later be exposed through Memory/Knowledge capabilities via adapters.

Implementation proceeds in small stages:
1. Capability contract and schema.
2. Execution envelope and trace validator.
3. In-process capability registry/dispatcher.
4. Cognitive state machine and DAG representation.
5. Benchmark suite and workload-specific budgets.
6. Local Worker process boundary.
7. Remote Worker protocol.
8. Coordinator and authoritative distributed heads.

No stage may claim remote/distributed guarantees until corresponding multi-process/multi-host tests demonstrate them.

## 10. Acceptance criteria for this architecture

- The same capability contract can run in-process and through a Worker adapter without changing its semantic input/output contract.
- Execution traces identify exact capability version, input/output digests, worker, parentage, status, and timing.
- Failures and retries remain inspectable and do not overwrite prior executions.
- Workflow dependency DAG validation rejects cycles; cognitive feedback occurs through explicit state transitions.
- Benchmarks quantify boundary overhead and batch benefits on documented hardware.
- Local cache loss does not destroy the authoritative knowledge history once the remote store/anchor stage is implemented.
- No claim of general intelligence, autonomous truth discovery, distributed consensus, or production-grade multi-host execution is inferred from architecture conformance alone.
