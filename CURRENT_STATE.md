[object Object]

## NCA-2.0v — cross-layer observational indistinguishability (protocol stage)

- Branch: research/nca-2-0v-cross-layer-observational-indistinguishability
- Base: NCA-2.0u validated documentation HEAD 48e6f7f978cb94063b553c8020022048668eeeff
- Protocol: docs/NCA_20V_CROSS_LAYER_OBSERVATIONAL_INDISTINGUISHABILITY.md and its zh-CN counterpart.
- Research question: whether signed lineage, collection witnesses, ledger/checkpoint, gossip receipts, receipt-head anchors, and finite trust-root inputs add any observable information about real-world independence.
- Paired-world rule: construct one canonical signed evidence package and reuse the exact same bytes under two hidden evaluator maps (independent control vs shared controller/upstream). Hidden actor/dependency labels never enter verification.
- Acceptance target: byte-identical verifier inputs, identical normalized layer outputs, zero false independence assertions, and explicit separation between protocol-validation coverage and independence-verification coverage.
- Current implementation: bilingual protocol; deterministic signed fixture spanning lineage, collection witness, ledger/checkpoint, checkpoint gossip, retainer receipt-head anchors, and finite trust root; separate VerifierPackage from evaluator-only hidden world metadata; focused tests for valid cross-layer verification, unproven independence, source/key mismatch, signed-parent tampering, event tampering/replay, receipt tampering, and root pin/retained-copy tampering.
- CI workflow includes the v branch, the u base branch for a future PR, the focused test/evaluator step, and a result artifact upload.
- Exact tested HEAD db0ef5bad84a90f079f38de37c9114e4ccd8340f passed Push CI #46878144407: 363 full tests, 10 focused tests, 10/10 evaluator assertions. Artifact #15602680410 was downloaded and parsed. PR-triggered CI for PR #36 is being checked separately. Earlier intermediate fixture-wiring failure remains preserved below.
- No production fusion, learning, lineage, signature, witness, ledger, gossip, receipt-anchor, or trust-root modules changed.
- Next: inspect the latest exact-head Push CI, fix any remaining failures, download/parse the result artifact, then update state/log/memory and open a PR without merging.


## NCA-2.0v exact-head result

- Exact HEAD: db0ef5bad84a90f079f38de37c9114e4ccd8340f.
- Push CI #46878144407 passed; full suite 363 tests; NCA-2.0v focused suite 10 tests; evaluator assertions 10/10.
- Artifact #15602680410 parsed; ZIP SHA-256 1a750f86d50d59f9ed8369b09721aef91bc1c230b87cc39b76f29a67f33180ea; JSON SHA-256 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf.
- Input bytes 14,737; canonical input SHA-256 d961b51d8a06a4fb40eb93386efce41c62c810f356bbf2db6a0044408b87c5db.
- Byte-identical input rate 100%; output invariance 100%; protocol validation coverage 100%; independence verification coverage 0%; independence-unproven rate 100% (6/6); false independence assertions 0; observation/truth/rollback assertions 0.
- All six verification layers validate while every independence flag remains false. This is one deterministic paired-world proof-by-construction, not a statistical estimate.
- PR #36 open, base NCA-2.0u; PR CI pending at this log entry. No merge performed.
