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
- Current exact-head validation: pending. Earlier intermediate CI run failed because tests still passed the evaluator fixture wrapper instead of its verifier_input; the test fixture was corrected in later commits. Preserve that failure as evidence and only close validation on the latest exact HEAD.
- No production fusion, learning, lineage, signature, witness, ledger, gossip, receipt-anchor, or trust-root modules changed.
- Next: inspect the latest exact-head Push CI, fix any remaining failures, download/parse the result artifact, then update state/log/memory and open a PR without merging.
