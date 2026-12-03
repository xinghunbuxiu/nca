# NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-07 — schema-v2 candidate integration

## Research question

Can the append-only evidence lifecycle be connected to the existing bounded symbolic cognitive cycle without changing the legacy schema-v1 cycle, while preserving evidence-level proof provenance and historically correct answers?

## Scope and implementation

- Candidate module: `nca/lifecycle_cognitive_cycle.py`.
- Tests: `tests/test_lifecycle_cognitive_cycle.py`.
- Design basis: `docs/NCA_COGNITIVE_LIFECYCLE_INTEGRATION_DESIGN_01.zh-CN.md`.
- The candidate is isolated and versioned (snapshot schema v2). It does not replace or modify the legacy `CognitiveCycle`.
- New questions construct an `EvidenceProjection` from currently ACTIVE evidence, then call the existing `InferenceEngine`.
- Each proof fact is annotated with stable `evidence_ids`; identical facts deduplicated by `FactMemory` retain every active evidence ID.
- Interaction records capture the lifecycle event sequence boundary at answer time.
- Restore validates event schema/order, historical evidence availability, proof-to-record fact identity, evidence-ID summaries, and recomputes every historical answer from the ACTIVE evidence at that historical boundary.
- Schema-v1 snapshots are not silently upgraded: the old representation lacks enough observation history to provide a lossless migration.

## Test coverage

Thirteen focused tests cover:
1. Legacy v1 cycle behavior remains unchanged.
2. Direct proof carries a stable evidence ID.
3. Duplicate identical observations preserve all IDs.
4. Retraction changes new answers while retaining historical proof.
5. Correction/re-inference uses only the replacement evidence ID.
6. Retraction of one source leaves another source available.
7. Conflict is recomputed from the ACTIVE projection.
8. Failed correction is atomic across both streams.
9. Snapshot/restore preserves lifecycle and interaction histories.
10. Restore rejects historical proof missing evidence IDs.
11. Restore rejects evidence introduced after the historical answer.
12. Restore rejects non-monotonic lifecycle boundaries.
13. Held-out composition after correction does not use the superseded edge.

## Exact-head validation

- Candidate implementation commit: `3423e9d`.
- Focused integration test commit: `7551b22`.
- Historical replay hardening commit / exact tested HEAD: `1e703ca64cee5af9658f128b1076f6f87abf5e3e`.
- Push CI #47056136224: **success**.
- PR CI #47056142996: **success**.
- Both workflows ran against the exact same HEAD SHA.

## Failure and correction history

- This archive records the successful candidate stage; it does not erase earlier failed experiments in the NCA-2.0z history.
- The implementation was deliberately kept separate from production cognition so that defects can be isolated without silently changing the legacy API or schema.
- Any future failure or semantic correction must be appended here as a dated amendment, not used to rewrite this result.

## Bounded conclusion

The tested candidate can connect evidence lifecycle state to the existing symbolic inference engine, preserve stable evidence IDs in proofs, recompute new answers from ACTIVE evidence, and validate historical answers against the evidence state at their recorded answer boundary.

This does **not** establish general language learning, broad generalization, autonomous truth discovery, causal understanding, neural foundation-model capability, or readiness for large-scale training. The tests are deterministic software-integration tests around the current bounded symbolic reasoner.

## Remaining review questions

- Strictly validate nested interaction-result schemas and types, including unexpected fields and malformed proof payloads.
- Check whether lifecycle-boundary replay is efficient enough for longer histories; if optimizing, preserve an independent correctness oracle.
- Add adversarial tests for interaction event duplication/reordering, question/result tampering, proof order/duplication, and malformed ID types.
- Confirm that all public API failures leave both event streams unchanged.
- Keep production integration and PR merge as separate approval gates.

## Reproduction

Run the repository's full CI workflows for the exact candidate commit and retain both Push and PR run IDs. Focused local test command:

```bash
python -m unittest tests.test_lifecycle_cognitive_cycle
```
