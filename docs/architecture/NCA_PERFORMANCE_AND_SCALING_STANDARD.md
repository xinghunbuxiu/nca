# NCA Performance and Scaling Standard

- Status: Initial measurement specification; numerical budgets are intentionally pending representative baselines.
- Date: 2026-12-07
- Architecture authority: `docs/architecture/ADR-0001-layered-cognitive-computing-architecture.md`

## 1. Objective

Prevent architectural overhead from consuming the resources NCA is intended to save. NCA targets ordinary computers and replaceable workers. Performance decisions must be based on reproducible measurements, not assumptions that distributed execution is inherently faster.

## 2. Boundary cost model

For a capability execution, total elapsed time is decomposed as:

`T_total = T_queue + T_dispatch + T_serialize + T_transfer + T_compute + T_storage + T_result`

Not every term exists in every execution mode. In-process calls should normally avoid queue, transport, and wire-serialization costs. Remote execution adds transport and coordination, and may be beneficial only when parallel work or specialized resources amortize those costs.

Track payload bytes separately from object-reference bytes. Prefer immutable object references for large materials; avoid repeatedly copying article bodies, datasets, or derived artifacts through every workflow edge.

## 3. Required benchmark dimensions

Each benchmark record must state:
- exact repository commit and benchmark version;
- CPU model/core count, RAM, storage type, OS/kernel, runtime and dependency versions;
- worker count and process topology;
- input record count, object sizes, and payload distribution;
- concurrency, batch size, and queue depth;
- cold/warm cache condition;
- network RTT/bandwidth/loss when remote;
- correctness checks and output digest;
- raw measurements and summary statistics.

Required metrics:
- wall-clock latency p50, p95, p99 and maximum;
- throughput (executions/s and records/s);
- CPU time/utilization;
- peak and steady-state RSS;
- bytes serialized and transferred;
- queue wait and dispatch overhead;
- storage read/write throughput and IOPS where available;
- cache hit/miss ratio;
- failure, retry, and timeout rate;
- recovery time after worker termination.

Do not report a single average as the only latency statistic.

## 4. Baseline matrix

The first benchmark suite should compare equivalent work and identical outputs across these paths:

| ID | Execution path | Purpose |
|---|---|---|
| B0 | Direct function call | Lower-bound reference |
| B1 | In-process Capability dispatcher | Contract/registry overhead |
| B2 | Local Worker process over IPC | Process isolation overhead |
| B3 | Remote Worker with small inline payload | Network + serialization overhead |
| B4 | Remote Worker with object references | Large-payload transfer avoidance |
| B5 | Single-item versus batched execution | Amortization and throughput |
| B6 | One Worker versus multiple Workers | Parallel speedup and coordination cost |
| B7 | Cold versus warm content-addressed cache | Storage/cache behavior |
| B8 | Worker crash and retry | Recovery and idempotency cost |

Benchmarks must compare semantically identical tasks. If execution order or nondeterminism changes outputs, record the variance and do not compare throughput as if the workloads were identical.

## 5. Workload classes

Maintain separate profiles rather than one global target:

1. **Hot-path small operation** — frequent parsing, normalization, lightweight retrieval and validation.
2. **Batch data operation** — many records, vectorized transforms, indexing and compaction.
3. **Long-running learning task** — cancellation, checkpoints, resource limits and recovery matter more than sub-millisecond dispatch.
4. **Large-object workflow** — source articles, corpora, archives and derived artifacts should move by object reference where possible.
5. **Remote parallel task** — only tasks with enough independent work to amortize queue, transport and coordination costs.

## 6. Decision rules

- Keep hot-path work in-process unless isolation or failure containment requires a boundary.
- Batch homogeneous work when measurements show lower per-item overhead and memory remains bounded.
- Use bounded queues and backpressure; never allow unbounded task accumulation.
- Set per-worker CPU, memory, disk, and concurrency limits.
- Use cancellation and deadlines for long-running tasks.
- Require idempotency keys or execution identities before automatic retry of side-effecting work.
- Cache only derived/rebuildable data; never let cache eviction delete the only authoritative source.
- Replicate only what a Worker needs; lazy-fetch immutable objects and verify their digests.
- Add remote workers only when measured throughput/availability/resource gains exceed network and coordination costs.
- Optimize measured bottlenecks; do not prematurely add vector databases, brokers, microservices, or distributed locks.

## 7. Regression policy

Initially collect reproducible baselines without declaring universal pass/fail thresholds. After at least three repeatable runs on a documented reference environment:
- publish workload-specific target ranges;
- define regression tolerance for p50/p95/p99, throughput, memory and transfer volume;
- separate noisy environment failures from deterministic regressions;
- preserve raw results, failed runs and environment metadata;
- compare exact commits and benchmark versions.

A performance improvement is accepted only if correctness and traceability remain intact. A faster path that drops provenance, uncertainty, event history, or failure records is not an acceptable optimization.

## 8. Initial implementation order

1. Add benchmark data model and deterministic synthetic workload fixtures.
2. Measure B0 and B1 before implementing remote execution.
3. Add B2 only after the capability contract stabilizes.
4. Add B3/B4 when a remote Worker protocol exists.
5. Add B5/B6 to determine batch size and parallel scaling.
6. Add B7/B8 alongside storage and retry semantics.
7. Set numerical budgets from collected evidence, not intuition.

## 9. Non-goals and limitations

This document does not claim that NCA currently has a distributed scheduler, production Worker pool, remote object store, vector retrieval service, or measured performance advantage. It defines how those features will be evaluated when implemented.
