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


## 2026-12-03 amendment — adversarial aliasing and evidence-ID validation

### Probe scope
The next adversarial gate tested mutable-object isolation across both histories and stricter evidence-ID structure:
- Mutating the object returned by `ask()` must not alter stored interaction history.
- Mutating nested data in `snapshot()` or the caller's snapshot after `restore()` must not alter internal history.
- Mutating the lifecycle object supplied to the constructor, or the public `cycle.lifecycle` view, must not alter the candidate's authoritative lifecycle history.
- Duplicate/reordered interaction sequences, altered question/answer payloads, malformed unhashable evidence IDs, and duplicate evidence IDs must be rejected.

### Failure history retained
- Commit `682b8f3` exposed three real mutable-aliasing defects: returned answer mutation, snapshot nested-result mutation, and caller snapshot mutation after restore. These were implementation defects, not invalid test fixtures.
- Fixes were developed in `d8df74d`, `6c4f83c`, and `7bb6dab`; the exact tested HEAD `7bb6dab239ba222e364d1e99179ca89ad50512b4` passed Push #47062602890 and PR #47062610889.
- A further external-lifecycle aliasing probe at `19570ab6e886170c09679eefb57b734af44cba86` failed Push #47067155681 / PR #47067164794, exposing that constructor input could mutate candidate state.
- Lifecycle detachment and additional adversarial checks were added in `823be9013204ed1413fe7197c75113276ca63e56`; Push #47067227454 / PR #47067235200 then failed one stale diagnostic assertion. The implementation emitted the stricter message `historical proof fact has invalid evidence IDs`, while the test expected `lacks evidence IDs`. This was classified as a test-oracle mismatch, not a new runtime defect.
- The assertion was corrected in `a57c85b598e5d14ceddee42a92dbc0da5737b399`.

### Exact-head result
- Exact HEAD: `a57c85b598e5d14ceddee42a92dbc0da5737b399`.
- Push CI #47067318780: success.
- PR CI #47067326331: success.
- Both workflows ran against the same exact SHA.
- Candidate stores its own restored lifecycle copy; the public lifecycle view is detached. Interaction and snapshot data returned to callers are deep-copied. Evidence ID summaries and proof evidence IDs are checked for valid list/string/uniqueness constraints.

### Bounded conclusion
The tested candidate now isolates the tested mutable object boundaries and rejects the tested malformed/duplicated evidence-ID structures. This does not prove every internal object graph is immutable, nor does it establish source truth, general learning, or model-scale cognitive capability.

### Next gate
Stress-test long histories and public API failure atomicity, then inspect nested interaction schema strictness and replay complexity. Any optimization must retain an independent replay/correctness oracle. Keep PR #41 open and unmerged.


## 2026-12-03 amendment — long-history replay optimization and stress gate

The next gate is archived separately as `NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08`; this amendment links the continuation without rewriting the original stage result.

- Code review identified repeated lifecycle-prefix scans and repeated evidence-index construction during historical interaction validation. Commit `fc89808969e54d06d8684504e667540abc9e46c0` changed validation to build the record index once, incrementally advance active evidence across ordered event boundaries, and reuse historical memory for repeated questions at the same boundary.
- Every historical answer is still independently recomputed with the existing inference engine and compared against its stored result. This optimization does not make cached answers inference inputs.
- Stress test commit `99325856dcd8ca362a8303aadb910cd65151b5a4` initially failed Push #47083295859 and PR #47083305268 because the tampered-proof test expected a later diagnostic. Restore correctly rejected the evidence-ID summary/proof mismatch earlier. This is retained as a test-oracle precedence mismatch.
- Corrected test expectation commit and exact tested HEAD: `52dbe00ca92929667117e2a507e44e2664db5924`.
- Push CI #47083567604 and PR CI #47083578955 both passed against that exact SHA.
- The stress fixture includes 500 evidence records, 250 retractions, one correction, multiple historical question boundaries, repeated same-boundary questions, snapshot/restore, historical evidence-reference tampering, and lifecycle event-order tampering.
- The optimization removes repeated prefix scans and redundant index construction, but no total linear-time or production-throughput claim is made. Inference is still rerun for each historical interaction, and memory reconstruction remains necessary when the lifecycle boundary changes.

Bounded result: the tested stress scenarios pass exact-head CI. This remains a deterministic software-validation result for an isolated symbolic candidate, not a general learning or model-scale capability. See `experiments/NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08/README.md`.
