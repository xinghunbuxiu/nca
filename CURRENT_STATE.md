[object Object]

## NCA-2.0v — cross-layer observational indistinguishability (protocol stage)

- Branch: research/nca-2-0v-cross-layer-observational-indistinguishability
- Base: NCA-2.0u validated documentation HEAD 48e6f7f978cb94063b553c8020022048668eeeff
- Protocol: docs/NCA_20V_CROSS_LAYER_OBSERVATIONAL_INDISTINGUISHABILITY.md and its zh-CN counterpart.
- Research question: whether signed lineage, collection witnesses, ledger/checkpoint, gossip receipts, receipt-head anchors, and finite trust-root inputs add any observable information about real-world independence.
- Paired-world rule: construct one canonical signed evidence package and reuse the exact same bytes under two hidden evaluator maps (independent control vs shared controller/upstream). Hidden actor/dependency labels never enter verification.
- Acceptance target: byte-identical verifier inputs, identical normalized layer outputs, zero false independence assertions, and explicit separation between protocol-validation coverage and independence-verification coverage.
- Current status: protocol/design only. Evaluator, tampering controls, focused tests, workflow branch filters/artifact upload, and exact-head CI remain pending. No production code changed.
- Next: implement a deterministic end-to-end fixture reusing existing APIs; verify every layer; add one-field-at-a-time tampering controls; then test and record evidence before any production change.
