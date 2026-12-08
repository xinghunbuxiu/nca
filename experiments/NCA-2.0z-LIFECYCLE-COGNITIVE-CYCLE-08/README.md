# NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08 — long-history stress and replay validation

## Research question

Does the isolated schema-v2 lifecycle cognitive-cycle candidate preserve historical evidence/proof correctness under a substantially longer evidence history, repeated answer boundaries, retractions/corrections, and adversarial snapshot tampering?

## Scope

- Candidate: `nca/lifecycle_cognitive_cycle.py`.
- Stress tests: `tests/test_lifecycle_cognitive_cycle_stress.py`.
- Preceding candidate and alias-isolation experiment: `experiments/NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-07/README.md`.
- No legacy `CognitiveCycle`, inference rule, or production learner was changed in this stress stage.

## Stress cases

Four focused stress tests cover:

1. Build a history containing 500 evidence records, perform 250 retractions and one correction, ask questions at multiple lifecycle boundaries, snapshot and restore the candidate, and verify the restored state.
2. Tamper with a historical proof's evidence reference and require restore to reject the inconsistent snapshot.
3. Tamper with lifecycle event ordering and require restore to reject the malformed history.
4. Record repeated questions at the same lifecycle boundary and verify that they remain distinct interaction/audit events.

The 500-record scenario is a deterministic software stress fixture. It is not a benchmark of real-world learning, semantic understanding, or production-scale throughput.

## Failure history — retained

- Initial stress-test commit: `99325856dcd8ca362a8303aadb910cd65151b5a4`.
- Push CI #47083295859 and PR CI #47083305268 failed because one test expected the later diagnostic `historical answer`.
- The restore validator correctly rejected the tampered proof earlier: its evidence-ID summary did not match the evidence IDs in the proof payload. The test had asserted the wrong validation-precedence point. This was classified as a test-oracle/diagnostic-order mismatch, not evidence of a lifecycle replay defect.
- Corrective test-oracle commit: `52dbe00ca92929667117e2a507e44e2664db5924`; changed the assertion to expect `evidence ID summary does not match its proofs`. The original failing run and assertion are preserved, not overwritten.

## Replay efficiency review

A code review found that historical validation repeatedly scanned lifecycle-event prefixes and rebuilt the evidence-record index for interactions. The candidate was optimized in commit `fc89808969e54d06d8684504e667540abc9e46c0`:

- Build the evidence-record lookup once per validation.
- Advance the active evidence set incrementally as historical event boundaries move forward.
- Reuse the reconstructed historical memory for interactions at the same boundary.
- Continue independently recomputing every stored historical answer with the existing inference engine and comparing the full result; the optimization does not turn prior answers into inference inputs.

This removes repeated prefix scans and redundant index construction. It does not establish linear total runtime: historical memory reconstruction at changed boundaries and per-interaction inference remain.

## Exact-head verification

- Corrective stress-test HEAD: `52dbe00ca92929667117e2a507e44e2664db5924`.
- Push CI #47083567604: **success**.
- PR CI #47083578955: **success**.
- Both workflows completed successfully against the exact same HEAD SHA.

## Bounded conclusion

The tested 500-record history, retraction/correction sequence, repeated same-boundary questions, historical proof-reference tampering, event-order tampering, and snapshot restore all pass the repository's exact-head Push and PR CI workflows.

This validates the enumerated deterministic software scenarios only. It does not establish general language learning, autonomous truth discovery, causal understanding, a neural foundation model, broad generalization, or readiness for large-scale training.

## Reproduction

Focused command:

```bash
python -m unittest tests.test_lifecycle_cognitive_cycle_stress
```

Run both repository Push and PR workflows for the exact candidate SHA and retain their run IDs.

## Next gate

Continue with adversarial mutation of nested snapshot/result fields and interaction event boundaries. Add larger histories only when they test a concrete correctness or scaling hypothesis; avoid brittle wall-clock assertions. Preserve every failure and subsequent correction as append-only amendments. PR #41 remains open and unmerged.


## Strict snapshot schema-version probe — failure retained, correction passed

- Probe commit: `4726ca35b005eab09578d4f340a4de3165b8b0b0`.
- The new restore test supplied schema versions `2.0`, `True`, and `"2"`, requiring all to be rejected.
- Push CI #47085453294 and PR CI #47085463517 failed after the full suite because `2.0 == 2` in Python; the restore validator accepted a float as the integer schema version. This was a real implementation defect, not a test-oracle mismatch.
- Fix commit: `e70215331819980bb78c37cd08483f5b7cdf1240`; restore now requires `type(schema_version) is int` before checking the supported version value.
- Exact-head Push CI #47086193266: **success**.
- Exact-head PR CI #47086202927: **success**.
- Both workflows validated the same exact SHA `e70215331819980bb78c37cd08483f5b7cdf1240`.
- Bounded conclusion: the schema-v2 restore boundary rejects the tested float, bool, and string impostors. This does not validate every nested snapshot field or establish broader cognitive capability.

## Next gate

Continue adversarial testing of nested snapshot/result structures and lifecycle interaction boundaries. Preserve original failures and fixes as append-only records; do not introduce timing-sensitive assertions. PR #41 remains open and unmerged.
