## NCA-2.0v — cross-layer observational indistinguishability (protocol stage)

- Branch: research/nca-2-0v-cross-layer-observational-indistinguishability
- Base: NCA-2.0u validated documentation HEAD 48e6f7f978cb94063b553c8020022048668eeeff
- Protocol: docs/NCA_20V_CROSS_LAYER_OBSERVATIONAL_INDISTINGUISHABILITY.md and its zh-CN counterpart.
- Research question: whether signed lineage, collection witnesses, ledger/checkpoint, gossip receipts, receipt-head anchors, and finite trust-root inputs add any observable information about real-world independence.
- Paired-world rule: construct one canonical signed evidence package and reuse the exact same bytes under two hidden evaluator maps (independent control vs shared controller/upstream). Hidden actor/dependency labels never enter verification.
- Acceptance target: byte-identical verifier inputs, identical normalized layer outputs, zero false independence assertions, and explicit separation between protocol-validation coverage and independence-verification coverage.
- Current implementation: bilingual protocol; deterministic signed fixture spanning lineage, collection witness, ledger/checkpoint, checkpoint gossip, retainer receipt-head anchors, and finite trust root; separate VerifierPackage from evaluator-only hidden world metadata; focused tests for valid cross-layer verification, unproven independence, source/key mismatch, signed-parent tampering, event tampering/replay, receipt tampering, and root pin/retained-copy tampering.
- CI workflow includes the v branch, the u base branch for a future PR, the focused test/evaluator step, and a result artifact upload.
- Exact documentation-updated HEAD ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa passed Push CI #46879022490 and PR CI #46879031874: each 77/77 steps, 363 full tests, 10 focused tests. Both artifacts were downloaded and parsed; embedded result JSON is byte-identical. Earlier intermediate fixture-wiring failure remains preserved below.
- No production fusion, learning, lineage, signature, witness, ledger, gossip, receipt-anchor, or trust-root modules changed.
- Next: design the acquisition-challenge observability experiment with explicit adversary tiers; do not implement or modify production fusion/learning until the protocol is reviewed.


## NCA-2.0v exact-head result

- Exact HEAD: ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa.
- Push CI #46879022490 and PR CI #46879031874 both passed (77/77 steps each); full suite 363 tests and NCA-2.0v focused suite 10 tests on each; evaluator assertions 10/10.
- Push artifact #15602258352 and PR artifact #15601599770 downloaded and parsed; embedded JSON files are byte-identical (SHA-256 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf).
- Input bytes 14,737; canonical input SHA-256 d961b51d8a06a4fb40eb93386efce41c62c810f356bbf2db6a0044408b87c5db.
- Byte-identical input rate 100%; output invariance 100%; protocol validation coverage 100%; independence verification coverage 0%; independence-unproven rate 100% (6/6); false independence assertions 0; observation/truth/rollback assertions 0.
- All six verification layers validate while every independence flag remains false. This is one deterministic paired-world proof-by-construction, not a statistical estimate.
- PR #36 open, base NCA-2.0u; PR #34 open. Both remain unmerged. No merge performed.


## NCA-2.0v status — closed at exact documentation HEAD

The current validated HEAD is ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa. Push CI #46879022490 and PR CI #46879031874 both succeeded (77/77 steps each; 363 full tests; 10 NCA-2.0v focused tests). Push and PR artifacts #15602258352 and #15601599770 were downloaded and parsed; the embedded JSON SHA-256 matches exactly. All 10 assertions passed. Protocol validation coverage is 100%, independence verification coverage is 0%, all 6 independence flags remain unproven, and false-independence assertions are zero. PR #34 and PR #36 remain open and unmerged.

## Next research
Design, but do not yet implement, a verifier-initiated acquisition-challenge experiment. Separate honest independent collectors, accidental shared upstream, common controller with multiple keys, adaptive replay/copy, and compromised witness. Measure which added observations are truly verifier-visible, what they establish, and which cases must remain UNKNOWN. No new vote channel and no production fusion/learning changes.


## NCA-2.0w — acquisition challenge observability (design opened)

- Branch: research/nca-2-0w-acquisition-challenge-observability
- Base docs HEAD: 1ac6e24f0fa9b8951ef49d01eaaff85b61d7d6d2; NCA-2.0v docs cleanup Push CI #46880556021 and PR CI #46880568021 both succeeded (76/76 steps each).
- Protocol: docs/NCA_20W_ACQUISITION_CHALLENGE.md and zh-CN counterpart.
- Existing-code review: nca/witness.py binds dual signatures to collection-event declarations and detects nonce reuse only within the supplied batch; no verifier-issued challenge registry is present. nca/revision.py provides bounded incremental rule revision; facts/inference provide narrow fact memory and explicit rule reasoning; concepts provides numeric unlabeled clustering. These remain separate components, not an integrated cognitive learning loop.
- Next: implement an isolated acquisition-challenge evaluator (M0-M2 first; M3 optional). Hidden controller/upstream maps remain evaluator-only; common-controller and undeclared-shared-upstream cases must remain UNKNOWN. No production fusion/learning/witness/lineage/signature changes.
- Child-friendly story seed is preserved in both protocol docs. No implementation or result is claimed yet.


## NCA-2.0x — first integrated symbolic cognition cycle

- Branch: research/nca-2-0x-first-integrated-cognitive-cycle (stacked on NCA-2.0w research branch; no merge performed).
- Adds nca/cognitive_cycle.py, joining explicit Chinese fact parsing, evidence memory, two auditable inference rules, counter-evidence/conflict handling, UNKNOWN, and snapshot/restore.
- Child-science seed: plants are living things; plants need water; trees are plants; animals are living things. Expected derivations, unknown soil claim, synthetic counterexample conflict.
- This is a narrow symbolic integration, not general intelligence or broad language learning. Numeric concept clustering and supervised feature rules remain separate.
- Focused tests and deterministic evaluator are added; CI result pending.


## NCA-2.0y — held-out composition and provenance (validation pending)

- Branch: research/nca-2-0y-heldout-composition-provenance, based on validated NCA-2.0x HEAD cf5f3f983a560d8278e760817329a9d033fb5f5f.
- NCA-2.0x Push CI #46887919483 and PR CI #46887929861 both passed; their cognitive-cycle JSON artifacts were downloaded and the embedded 4,196-byte JSON files matched byte-for-byte (SHA-256 ee8050f771062de19453ad56fc486c26292c112fc321aff2b91d8c975f5eb525).
- NCA-2.0y adds held-out fern/moss/plant entities to test two-hop IS_A composition and inherited REQUIRES; it checks proof-level evidence/source preservation, distinct declared sources, snapshot restore, and UNKNOWN for missing links.
- Adds six focused tests, deterministic evaluator, bilingual protocol docs, and CI artifact upload. No inference or production learning rule changed.
- Current NCA-2.0y head after initial implementation: da612726ff22d1270cc5a186212e69dd5133afad. CI pending.
- Limit: this is a small deterministic symbolic composition test, not a broad language-generalization benchmark. Source labels do not prove real-world independence.
- PR #39 remains open/unmerged. Do not merge without explicit user approval.


## NCA-2.0z — append-only evidence lifecycle prototype (validation pending)

- Branch: research/nca-2-0z-evidence-lifecycle-revision; based on validated NCA-2.0y HEAD c0270327253ad3a13a6e9b994d646be5142957a3.
- Added isolated prototype nca/evidence_lifecycle.py. Production CognitiveCycle, FactMemory, InferenceEngine, fusion, and learners remain unchanged.
- Semantics: stable evidence IDs; immutable historical facts; explicit ACTIVE / RETRACTED / SUPERSEDED states; scoped retraction; explicit correction with replacement link; active-only inference projection; snapshot/restore.
- Added tests/test_evidence_lifecycle.py (7 focused tests), experiments/evaluate_evidence_lifecycle.py (6 evaluator assertions), bilingual docs, and CI branch/test/artifact wiring.
- CI has not yet been observed for this branch. Do not claim validation until Push and PR workflows pass and their JSON artifacts are compared.
- Known boundary: correction is an explicit source/human operation, not autonomous truth discovery. No authorization, trusted timestamp, distributed consensus, or tamper-proof storage.
- Child-story seed: a mistaken tree classification is corrected without erasing the original note; the system uses only active evidence while preserving the revision trail.


## NCA-2.0z — exact-head CI and artifact validation

- Exact HEAD: `30c2afb86a2ad8b8337cd3a8b3ffdfb297e4978d`.
- Push CI #46903861838 and PR CI #46903878943 both passed.
- Both lifecycle artifacts were downloaded and parsed. Embedded JSON is byte-identical (1,014 bytes; SHA-256 `fc5198dcaf76e76e6e96e50642532e53d4bcd79002548aaa7f43b91c0a2e5608`).
- Six evaluator assertions passed: scoped retraction; inactive evidence excluded from inference; superseded history preserved; failed correction atomic; snapshot/restore preserves history; unsupported claim not promoted. Result: 4 records, 2 active, 2 closed, 5 events.
- Adversarial testing exposed test-fixture inconsistencies; failures are preserved in DEVELOPMENT_LOG. Final code rejects supersession links to missing or earlier records.
- This validates the isolated lifecycle prototype only. No production cognitive-cycle integration, autonomous truth discovery, authorization, trusted timestamp, distributed consensus, or tamper-proof storage.
- PR #41 remains open and unmerged. Continue adversarial snapshot/event validation before declaring the stage fully closed.
## Permanent experiment archive rule

All NCA experiments — successful, failed, negative, inconclusive, superseded, or invalidated — are permanent research records. No failed run or original interpretation may be silently deleted or overwritten. Later experiments link to earlier records; corrections are dated amendments. Each finalized experiment records exact commit, method, inputs, raw results, failure classification, bounded conclusion, CI run IDs, artifact hashes, and reproduction steps. See docs/EXPERIMENT_ARCHIVE_STANDARD.md.

### NCA-2.0z latest strict-event-validation pass

- Exact HEAD: `f7e539239fbb22387a26bcedd3a99b311afa861f`.
- Push CI #46905629023 and PR CI #46905642558 both succeeded.
- Push artifact #15618292300 and PR artifact #15619056176 were downloaded and compared. Both contain the 1,014-byte `nca_2_0z_evidence_lifecycle.json`; SHA-256 is `fc5198dcaf76e76e6e96e50642532e53d4bcd79002548aaa7f43b91c0a2e5608` for each.
- All six evaluator assertions remain true; 4 records, 2 active, 2 closed, 5 events. This evaluator artifact is unchanged from the prior validated baseline; the new commit adds strict event-schema and rejected-observation/parser-consistency tests.
- Four additional adversarial tests were added for tampered rejected-observation status/reason and extra fields in observed/rejected events.
- Scope remains an isolated evidence-lifecycle prototype. This does not establish autonomous truth discovery or general model capability.
## NCA-2.0z-EVENT-ORDER-01 — failure retained, correction under verification

- Permanent record: `experiments/NCA-2.0z-EVENT-ORDER-01/README.md`.
- Test commit `b929f85d39c284718147cb77f7ef114e6e85f3a1` exposed a real restore-validation defect: PR CI #46912191184 failed after 417 tests, with exactly one failure: `test_restore_rejects_observation_events_out_of_evidence_id_order` — expected ValueError was not raised.
- The malformed snapshot swapped two valid observation payloads while retaining contiguous event sequence numbers. Restore accepted it, proving that event sequence continuity alone did not enforce evidence creation chronology.
- Classification: implementation defect; test fixture is valid. The failed run is permanent evidence and is not superseded or erased.
- Corrective code commit: `47d65632f64e9082d82bc5ecc8908d68b404e2b8`; it enforces sequential evidence introduction IDs and active-state replay across OBSERVED, CORRECTED, and RETRACTED events.
- Verification for corrected commit: Push CI #46912456808 and PR CI #46912470708 were running when recorded. Do not mark fixed/verified until both complete successfully on the exact corrected HEAD.
## NCA-2.0z-EVENT-HISTORY-02 — duplicate and omitted event experiment

- Permanent record: `experiments/NCA-2.0z-EVENT-HISTORY-02/README.md`.
- Prior event chronology correction commit `47d65632f64e9082d82bc5ecc8908d68b404e2b8` passed Push CI #46912456808 and PR CI #46912470708.
- Test commit `33d2f63d5a9fe94ac3d5527386f1b66b82ec5937` adds duplicate observation, duplicate retraction, omitted introduction, and intentionally accepted omission of a rejected-only event tests.
- The rejected-only omission test documents a real integrity boundary: without a cryptographic commitment/external checkpoint, restore cannot know a rejected observation was deleted because it created no evidence record.
- CI for the test commit was not yet confirmed at the time of this entry. Do not claim pass until exact-SHA Push and PR workflows complete.


### NCA-2.0z-EVENT-HISTORY-02 — CI failure retained; correction pending

- Push #46913644614 and PR #46913660414 for code commit `33d2f63d5a9fe94ac3d5527386f1b66b82ec5937` both failed after 421 tests, with one diagnostic-precedence failure in `test_restore_rejects_duplicate_observation_event`.
- Duplicate OBSERVED event was rejected, but creation-order validation ran before duplicate-introduction detection. The same failure persisted on later heads `418afa20b4a720089836a69878fe1c732e9ab4dc` and `8a3cd4a201ba3a64a2f4e8683ad84858ea066877`; see experiment archive amendment for exact runs and classification.
- Fix commit: `13928c6d9620cd6dbf9a356798becb03c0039a9f`, with duplicate detection now preceding sequential-ID validation.
- Archive and development log amended without replacing the original failed results. Exact-SHA Push/PR CI for the fix is still required; do not mark this experiment passed yet.


### NCA-2.0z-EVENT-ANCHOR-03 — signed lifecycle event ledger integration

- New isolated adapter `nca/evidence_lifecycle_ledger.py` maps one lifecycle event to one signed Ed25519 ledger envelope, reusing `nca/signatures.py` and `nca/ledger.py`; no second hash-chain implementation was introduced.
- New tests in `tests/test_evidence_lifecycle_ledger.py` cover rejected-only event omission, no-checkpoint vs anchored status, idempotent append, divergent history refusal, and truncation below a signed checkpoint.
- Initial test commit `d61ab8e954a27a2c41c2c25c29ef344e0ec66759` failed Push CI #47013629945 (426 tests, one error) due to a test fixture writing a literal backslash-n instead of a newline. This is preserved in the experiment archive.
- Fixes: verifier status propagation `9ea8de0b4f0260ed3531bdaf47eeab82a4736b85`; test fixture correction `fa4c433648a0098ae3d27712040f7344e8975029`.
- Experiment archive: `experiments/NCA-2.0z-EVENT-ANCHOR-03/README.md`. Exact final Push/PR CI is pending; do not mark verified yet.
- `fully_anchored` is deliberately true only when snapshot events match signed ledger entries and the external checkpoint verifier returns `ANCHORED`. A signed but uncheckpointed tail remains unanchored.


## NCA-2.0z-EVENT-ANCHOR-03 — exact-head verification

- Six lifecycle-ledger tests now cover rejected-only event omission, checkpoint gating, idempotent append, divergent prefix refusal, checkpointed truncation, and a signed unanchored tail.
- Exact code/test HEAD `d054d182e22ba336914e3c816597c3081f8fa95b`: Push #47013929645 and PR #47013935824 passed.
- Exact archive HEAD `6c0e21da1f91271978b5f18beb0bca557958afbf`: Push #47013944974 and PR #47013954189 passed.
- The first failure was a test fixture newline-encoding defect and remains permanently documented in the experiment archive.
- Scope: signed event-history consistency and external checkpoint status only; no claim of source truth or real-world independence.


## NCA-2.0z EVENT-ANCHOR-03 — append-path hardening exact-head result

- Exact code/test HEAD: `66937fade02fcce21e651fd9310b4d2e1838942a`.
- Push CI #47014925061 and PR CI #47014930718 both passed.
- The lifecycle signed-ledger focused suite has eight tests: rejected-only event omission, checkpoint gating, unanchored signed tail, invalid lifecycle mutation rejected before signing, existing signature-chain validation on idempotent append, idempotent matching prefix, divergent prefix refusal, and checkpoint truncation detection.
- Append validates a restored lifecycle snapshot before signing and validates an existing signature chain even when the operation would append zero entries.
- The earlier newline-fixture failure remains permanently documented. The successful exact-head run does not erase it.
- Bounded conclusion: tested append-path consistency and signature tamper rejection are validated. No claim of source truth, trusted time, multi-writer safety, independent custody, or tamper-proof storage.


## NCA-2.0z-KEY-ROTATION-04 — exact-head verification

- Permanent record: `experiments/NCA-2.0z-KEY-ROTATION-04/README.md`.
- Initial test-oracle commit `9ffd5c1b01e819e15259b026dac2c05683e28a84` failed Push CI #47017802744 after 431 tests with two incorrect expected-status assertions. The verifier correctly returned `VALID_PRE_REVOCATION` and `VALID_PRE_COMPROMISE`; the test incorrectly expected the key-record field names. This is classified as a test-oracle defect and is preserved.
- Corrected exact HEAD `1d43b09045b28eae574582e3de146d3dbb14be56`: Push CI #47017813313 and PR CI #47017819878 both passed.
- The experiment demonstrates separate status dimensions: historical signature validity, current key trust, and external history anchoring. Old pre-revocation/pre-compromise signatures remain historically checkable while `trusted_now=False`; the replacement active key is `VALID` and currently trusted. Matching lifecycle history with a valid external checkpoint reports `ANCHORED`.
- Anchoring does not prove source-statement truth, trusted time, secure key custody, identity uniqueness, or independent checkpoint custody. This is not a new cognition capability and does not imply production integration.


## NCA-2.0z-KEY-REGISTRY-CHRONOLOGY-05 — failure preserved; fix under verification

- Permanent record: `experiments/NCA-2.0z-KEY-REGISTRY-CHRONOLOGY-05/README.md`.
- Probe commit `3f8692f1e0b9b59eb2cd9c5a0e01e5aaf58c6d80`: Push CI #47023707890 and PR CI #47023714730 failed after 434 tests with three failures. Two exposed missing validation for revocation/compromise dates before key activation; one exposed incorrect precedence when revocation predates compromise.
- Archive-only commit `6e9d5219aae94b773c808e8ddc8e2fd15c8b6a10` inherited those same three failures (Push #47023726104, PR #47023732438); not counted as new defects.
- Fix commit `d86b03ce13e8ec2dbab2bb3a08a9b603041dd29a` validates status dates against `active_from` and chooses the earliest trust-ending event.
- Expanded ordering tests commit `61977943a4e1dcc06556c7bb566fe900b47349e1` adds cases for both revocation-first and compromise-first timelines.
- Exact-head CI is pending. No pass claim until both Push and PR checks complete.



## NCA-2.0z-KEY-REGISTRY-CHRONOLOGY-05 — same-day ambiguity probe

- Probe commit `eb33dd3ea44d48e2af7b509c4e51eda28d0b21f4`: Push #47032115440 and PR #47032122651 failed after 438 tests with two failures. Equal revocation/compromise dates caused arbitrary first-list-item precedence.
- Failure classification: real status-classification ambiguity, not a fixture error.
- Fix commit `737aa4230bebc9cc4452db741d839b81a8c126f7` introduces explicit `VALID_PRE_TRUST_TERMINATION` and `KEY_TRUST_TERMINATED` statuses when both trust-ending causes share the earliest date.
- Exact corrected-head Push/PR CI pending. Do not close the experiment until both pass.


## NCA-2.0z strict key-date format probe — correction awaiting CI

- Probe commit `36589336501facd7ad117f867472977b79656d8d`: Push CI #47034898858 and PR CI #47034904929 both failed after 442 tests with seven failures.
- Defects: permissive ISO parsing accepted compact/week-date forms; empty optional revocation/compromise dates were treated as absent; envelope issue and verifier as-of dates accepted non-canonical forms.
- Classification: real input-validation defect. Failure details are preserved in `experiments/NCA-2.0z-KEY-REGISTRY-CHRONOLOGY-05/README.md` and `docs/DEVELOPMENT_LOG.md`.
- Fix commit: `d5f55939f0d3287bfd961895d15d6230dff47b36` enforces canonical `YYYY-MM-DD` and treats only `None` as an absent optional trust date.
- Exact-SHA Push/PR CI for the fix is pending. Do not mark this experiment closed until both pass.


## NCA-2.0z strict key-date format — exact-head validation passed

- Fix commit `d5f55939f0d3287bfd961895d15d6230dff47b36` passed Push CI #47035356745 and PR CI #47035363445.
- Experiment archive commit `0249a3c4780702ccf56cfdfb3fa0bc07ca0442e8` passed Push CI #47035458738.
- Development log commit `f7995979ce3790b6e37605b8b5c0f150e180957d` passed Push CI #47035465923 and PR CI #47035468248.
- This state update's prior commit `eece4bd5036d2eff1569f7001ae69880ec1efeaa` passed Push CI #47035497504 and PR CI #47035505707.
- The four strict-format defect groups are corrected and exact-head validated. Further boundary tests for invalid calendar dates, non-string inputs, and leap days remain open.


## NCA-2.0z KEY-REGISTRY-CHRONOLOGY-05 — calendar boundary validation passed

- Boundary probe commit `35e79df9a60d03f3422f0c0eda4336e944e5a4dc` passed exact-SHA Push CI #47036255424 and PR CI #47036258541.
- Verified rejection of impossible dates (including February 30, April 31, and month 13), rejection of non-string date values at public entry points, correct leap-day handling (2024 accepted; 2025 rejected), and `INVALID_PAYLOAD` for an envelope with an impossible issued date.
- Archive update commit `cb18cd14af092f5dcac2a35233a4ff6626dfc19b` records the full probe result. Its CI and the current-state update CI are being checked separately.
- Date-format and calendar-boundary probes are closed for the tested entry points. Trust-time, trusted timestamp, key custody, identity uniqueness, and independent governance remain out of scope.


## 2026-12-03 — direction audit and next-stage guardrail

### Audit conclusion

The active NCA direction remains consistent with `docs/ARCHITECTURE.md`, `docs/RESEARCH_PROTOCOL.md`, and the NCA-2.0x/2.0y/2.0z research boundaries: one central cognitive core; explicit evidence, concepts, hypotheses, and decisions; auditable inference; UNKNOWN when support is missing; offline CPU-first reproducibility; and no capability claim beyond measured tests.

### Drift risk identified

Recent NCA-2.0z work spent several consecutive experiments on signed ledgers, key rotation, key-date chronology, and trust metadata. These are relevant to evidence provenance and audit integrity, but they are supporting infrastructure, not cognitive learning or reasoning capability. The work did not alter production cognition, and must not be counted as progress toward a completed cognitive model. Continuing to deepen key-management mechanics without a direct cognitive requirement would be scope drift relative to the architecture's instruction to prove the single-machine cognitive core first.

### Guardrails from this audit

1. Treat NCA-2.0z evidence lifecycle and its cryptographic adapters as supporting evidence-integrity work; keep them isolated unless a specific cognitive-cycle acceptance test requires integration.
2. Do not start another key-registry/cryptographic-hardening branch by default. Only pursue a security follow-up when a concrete threat invalidates a required cognitive experiment or its reproducibility.
3. Return the main research path to cognition: connect the validated evidence lifecycle semantics to the existing `CognitiveCycle` through a narrowly scoped design and adversarial test plan first; do not modify production modules until the design and acceptance criteria are reviewed.
4. Next cognitive milestone must measure behavior beyond infrastructure: evidence correction followed by re-inference, preserved proof provenance, conflicts/UNKNOWN after correction, snapshot/restore equivalence, and held-out composition. Report accuracy, coverage, robustness, and limitations separately.
5. Keep numeric concept discovery and symbolic Chinese fact reasoning as distinct representations until a justified bridge is experimentally specified. Do not claim a unified learner or large-scale training readiness.
6. Preserve all failed, negative, and superseded experiments. Keep the future children's growth album grounded in archived experiments, including mistakes and uncertainty.

### Exact CI closure for this audit's source records

- Chronology archive update `cb18cd14af092f5dcac2a35233a4ff6626dfc19b`: Push #47036787617 and PR #47036792619 passed.
- This current-state update `744a15669fbcee3431a38f17660aac886a5ef049`: Push #47036802237 and PR #47036810826 passed.
- Development-log update `17aea57d5693872bb84e8c2fbb48aae8149aa2f4`: Push #47036823551 and PR #47036830270 passed.


## NCA cognitive-cycle integration — design-only next step

- Design: `docs/NCA_COGNITIVE_LIFECYCLE_INTEGRATION_DESIGN_01.zh-CN.md`.
- Audit found no change to the project's core direction, but identified a drift risk: recent cryptographic/key-registry work is evidence-integrity support, not cognitive capability. It must not become the mainline by default.
- The design proposes a single evidence source of truth, ACTIVE-only inference projection, separate lifecycle and interaction event streams, and explicit snapshot schema migration limits.
- Acceptance scenarios cover correction/retraction followed by re-inference, provenance, conflict/UNKNOWN, multi-source scope, snapshot restore, adversarial replay, and held-out composition.
- This is a design artifact only. No production code changed and no integration capability is claimed. Implementation must wait until boundaries and tests are reviewed.


## 2026-12-03 — code-level integration design review addendum

- Reviewed current CognitiveCycle, EvidenceLifecycle, FactMemory, InferenceEngine, and existing cognitive-cycle tests.
- Critical gap: inference proofs currently serialize Fact fields but not stable EvidenceRecord IDs. Integration must attach stable `evidence_ids` to each proof, including all IDs when identical observations are deduplicated in the FactMemory projection. Source strings alone are insufficient provenance.
- New questions must recompute from ACTIVE evidence; historical QUESTION_ANSWERED events may preserve the answer/proof reference for audit but must never become inference inputs.
- Added explicit candidate API, schema-v2 snapshot contract, v1 non-lossless migration warning, and named regression tests to `docs/NCA_COGNITIVE_LIFECYCLE_INTEGRATION_DESIGN_01.zh-CN.md`.
- Design-only. No production code changed. The next gate is a minimal provenance-mapping prototype; no expansion of inference rules or cryptographic infrastructure.


## NCA-2.0z-PROOF-PROVENANCE-06 — isolated proof evidence-ID projection

- Added `nca/evidence_projection.py` and `tests/test_evidence_projection.py`.
- Exact test commit `4c5be8213d93233600c7bd01758be4c37d3e6f11`: Push CI #47044278740 and PR CI #47044276726 both passed.
- Verified stable evidence-ID annotation for direct and derived proofs, preservation of all IDs across exact-fact deduplication, separate source provenance, exclusion of retracted records from new projections, and rejection of proof facts outside the active projection.
- This remains an isolated supporting prototype, not production CognitiveCycle integration. No inference rule changed; no model-learning capability is claimed.
- Next gate: test correction/retraction plus snapshot/restore and cross-reference integrity before considering any core integration.


### Proof provenance prototype follow-up — exact CI passed

- Follow-up test commit `d47daf1a2ec3ff3b290e61b7dde37767ad1c0803` added correction/re-inference, snapshot restore, retracted-evidence persistence, atomic failed correction, and stale-proof rejection tests.
- Exact-SHA Push CI #47045180534 and PR CI #47045173309 both passed.
- Together with the first six tests (Push #47044278740 / PR #47044276726), the isolated projection prototype now has 11 passing focused cases in full repository workflows.
- Archive `experiments/NCA-2.0z-PROOF-PROVENANCE-06/README.md` records both rounds. Still no production CognitiveCycle integration or combined schema-v2 snapshot implementation.




## NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-07 — schema-v2 candidate exact-head result

- Candidate exact HEAD: `1e703ca64cee5af9658f128b1076f6f87abf5e3e`.
- Push CI #47056136224 and PR CI #47056142996 both passed on the exact same SHA.
- Added isolated `nca/lifecycle_cognitive_cycle.py` and 13 focused tests in `tests/test_lifecycle_cognitive_cycle.py`; legacy `CognitiveCycle` and schema-v1 behavior remain unchanged.
- New questions recompute from ACTIVE evidence. Proof facts carry stable `evidence_ids`, including all IDs for identical observations deduplicated by FactMemory.
- Historical interactions store a lifecycle event sequence boundary. Restore checks evidence active at that boundary and recomputes the historical answer from that historical projection before accepting the snapshot.
- Permanent archive: `experiments/NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-07/README.md`.
- Bounded conclusion: this validates an isolated schema-v2 integration candidate, not production replacement, broad language learning, autonomous truth discovery, a neural foundation model, or large-scale training readiness.
- Next: adversarially validate nested result schemas, event ordering/duplication, proof tampering, malformed IDs, atomic failure, and long-history replay behavior. Keep PR #41 open/unmerged.


## NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-07 — adversarial isolation exact-head result

- Exact HEAD: `a57c85b598e5d14ceddee42a92dbc0da5737b399`.
- Push CI #47067318780 and PR CI #47067326331 both passed against the exact same SHA.
- The adversarial gate covered mutation of `ask()` results, nested snapshot data, caller-owned snapshots after restore, constructor-supplied lifecycle objects, and the public lifecycle view; it also covered interaction ordering/tampering and malformed/duplicate evidence IDs.
- Candidate now owns a restored lifecycle copy; the public lifecycle property returns a detached view; returned interaction/snapshot structures are deep-copied. Evidence ID structures are strictly validated.
- Failure history remains permanent: three aliasing defects were exposed at `682b8f3`; external lifecycle aliasing was exposed at `19570ab`; a stale diagnostic expectation failed at `823be90` and was corrected in `a57c85b`. See the experiment archive and DEVELOPMENT_LOG for run IDs and classification.
- Bounded conclusion: tested mutable alias boundaries and malformed ID cases now pass. This is still an isolated schema-v2 candidate around the existing bounded symbolic reasoner, not a foundation model or large-scale training system.
- Next: stress-test long histories, verify failure atomicity across lifecycle and interaction streams, and inspect nested result schema strictness/replay complexity. Do not merge PR #41 without explicit approval.


## NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08 — long-history stress exact-head result

- Permanent experiment record: `experiments/NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08/README.md`.
- Candidate code optimization: `fc89808969e54d06d8684504e667540abc9e46c0`; historical validation now builds the evidence lookup once, incrementally advances ACTIVE evidence across ordered event boundaries, and reuses historical memory for repeated questions at the same boundary.
- Each historical answer is still independently recomputed and compared with its stored result; cached answers are not inference inputs.
- Stress-test commit `99325856dcd8ca362a8303aadb910cd65151b5a4` exposed a stale test expectation: restore correctly rejected evidence-ID summary/proof mismatch before the later historical-answer diagnostic. Failure retained in the archive.
- Corrected exact HEAD: `52dbe00ca92929667117e2a507e44e2664db5924`.
- Push CI #47083567604 and PR CI #47083578955 both passed against the same exact SHA.
- Four stress tests cover a 500-record history, 250 retractions and one correction, repeated questions at the same boundary, snapshot/restore, tampered historical evidence references, and tampered lifecycle event order.
- Bounded conclusion: these deterministic stress and tamper scenarios pass. No total linear-time, production-throughput, general learning, autonomous truth-discovery, foundation-model, or large-scale-training claim is made.
- PR #41 remains open and unmerged. Next: nested snapshot/result mutation and interaction-boundary adversarial tests; avoid brittle timing assertions.


## NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08 — strict schema-version correction exact-head result

- Probe commit `4726ca35b005eab09578d4f340a4de3165b8b0b0` added restore cases for schema versions `2.0`, `True`, and `"2"`.
- Push CI #47085453294 and PR CI #47085463517 failed: Python numeric equality allowed float `2.0` to pass the prior equality-only schema check. This was a real implementation defect.
- Fix commit: `e70215331819980bb78c37cd08483f5b7cdf1240`; restore now requires the schema version's exact type to be `int`.
- Exact-head Push CI #47086193266 and PR CI #47086202927 both succeeded against the same SHA.
- The failed probe and fix are permanently recorded in experiment 08. This closes only the tested schema-version type boundary, not all nested snapshot validation.
- Next: adversarial nested snapshot/result mutation and interaction-boundary testing. PR #41 remains open and unmerged.

## NCA-2.0z-MULTIHOP-LIFECYCLE-09 — 多跳推理生命周期验证

- 新增多跳 provenance 测试：两条 IS_A 前提分别绑定稳定 evidence ID；撤回前提后新答案转为 UNKNOWN，历史 DERIVED 证明仍保留。
- 新增纠错测试：替换旧前提后，新推理不得引用旧 evidence ID；补齐新链路后才重新 DERIVED。
- 提交 `824810fde43d582a17b00bb7c2f7dc82770be058` 的 Push CI #47096269017、PR CI #47096277225 均成功，验证同一 SHA。
- 实验档案：`experiments/NCA-2.0z-MULTIHOP-LIFECYCLE-09/README.md`。
- 结论仅限既有符号规则与证据生命周期的组合行为；不代表通用语言学习或大规模训练就绪。PR #41 仍未合并。


## NCA-2.0z-TEST-DISCOVERY-10 — 测试发现位置审计

- 复核发现早先提交 `824810fde43d582a17b00bb7c2f7dc82770be058` 的两个多跳测试被放在 `unittest.main()` 之后且不属于测试类，因此未被正常 unittest discovery 发现。
- 原先 Push CI #47096269017、PR CI #47096277225 虽成功，但不能证明这两个测试执行过。该测试组织缺陷永久保留，不改写原始历史。
- 修正提交 `c68951a969b1bf00903d41937419353b938d0fcd` 将测试移入测试类并将 main guard 放回文件末尾；Push CI #47099423946、PR CI #47099430868 均成功，同一 SHA，85/85 步完成。
- 详见 `experiments/NCA-2.0z-TEST-DISCOVERY-10/README.md`。

## NCA-2.0z-MULTIPATH-11 — 多路径推理与局部撤回

- 测试提交 `9f2a0392b3ed6e9b716712442ab8f0746fcde02a` 验证两条不同 IS_A 多跳路径可分别证明同一结论；撤回路径 A 的前提后路径 B 仍可推导；再撤回路径 B 后结论变为 UNKNOWN。
- 快照恢复保留两个证明路径、单路径证明及 UNKNOWN 历史回答。
- Push CI #47100414602、PR CI #47100421912 均成功，同一 SHA，完整 84 步完成。
- 不将不同路径或 source 标签等同于真实来源独立性；该结果仅验证当前符号推理与证据生命周期组合。
- 详见 `experiments/NCA-2.0z-MULTIPATH-11/README.md`。PR #41 仍保持未合并。


## NCA-2.0z-DUPLICATE-EVIDENCE-12 — 同命题多证据记录独立撤回

- 研究问题：同一命题由不同生命周期证据记录支持时，局部撤回是否只移除指定记录的当前支持；全部撤回后是否回到 UNKNOWN；历史回答和快照是否保留当时证据边界。
- 初始测试提交 `ac99f76e63cb918c26cecbde15ccb4ed7afc544b` 的 Push CI #47108769774 和 PR CI #47108778641 均失败（498 项测试中只有新增测试的一个断言失败）。分类为测试 oracle 缺陷：测试错误地把相同命题等同于完全相同的 Fact；Fact.key 还包含原始证据文本与来源。
- 失败未删除，完整记录见 `experiments/NCA-2.0z-DUPLICATE-EVIDENCE-12/README.md`。
- 修正提交 `2a6366dc24c80c324b327482653fce18009ce1cb`：只筛选 DIRECT proofs 并逐条核对 evidence ID；Push CI #47109387118 与 PR CI #47109395641 均 success，85/85。
- 结果：撤回 source-A 后 source-B 仍能支持当前 DIRECT 结论；撤回 source-B 后状态为 UNKNOWN；历史初始回答保留两条记录的 ID，快照恢复一致。
- 结论边界：不同记录/source 标签不证明现实世界来源独立，也不证明陈述真实。未验证自主知识发现、自然语言理解、因果推理、神经基础模型或大规模训练。


## NCA-2.0z-NEGATIVE-INHERITANCE-13 — 否定属性继承边界

- 研究问题：上位类的负向 REQUIRES 证据是否会被错误推广到子类。
- 测试构造：植物不需要盐 + 蕨类属于植物，查询蕨类是否需要盐；要求 UNKNOWN。随后加入蕨类直接负向证据，要求 DIRECT/false；撤回该直接证据后再次要求 UNKNOWN。
- 精确代码提交 `0818c7f3ca35e05075cb079ef5f262df40cb72c7`：Push CI #47110953282、PR CI #47110963002 均 success，85/85。
- 结果：负向 REQUIRES 不从上位类自动继承；子类直接负向证据仅支持该子类命题，撤回后回到 UNKNOWN；历史回答和快照恢复一致。
- 永久档案：`experiments/NCA-2.0z-NEGATIVE-INHERITANCE-13/README.md`。
- 结论边界：这是当前有限规则的保守边界，不代表现实世界所有属性的通用继承规律，不证明一般语义理解、因果推理、神经基础模型或大规模训练。


## NCA-2.0z-ORDER-INVARIANCE-14 — 证据输入顺序不变性

- 精确代码/测试 HEAD：`936ab6ef28fdd650429fd4085c2429f7338904a8`。
- Push CI #47130677031 与 PR CI #47130690348 均 success，均为 85/85 steps，且针对同一 SHA。
- 三种输入顺序（正序、逆序、交错）加载相同五条证据后，查询“蕨类需要水吗？”均得到 CONFLICT、polarity=None，规范化证明集合均为三条：两条正向派生路径与一条直接负向证据。
- 规范化时核对事实、规则、极性和来源，并验证 evidence ID 映射；不要求不同插入顺序生成相同 ID。三种顺序均通过 snapshot/restore 一致性检查。
- 永久档案：`experiments/NCA-2.0z-ORDER-INVARIANCE-14/README.md`。
- 结论仅限固定五条合成证据与当前有限规则，不证明真实来源独立、陈述真实、通用语言学习、因果推理或大规模训练能力。PR #41 仍开放且未合并。


## NCA-2.0z-QUESTION-ORDER-15 — 提问顺序与证据状态隔离

- 精确代码/测试 HEAD：`a0ded796d925754307f627b45c072778cec45f6c`。
- Push CI #47133255542、PR CI #47133268405 均 success，85/85 steps，针对同一 SHA。
- 固定三条知识、三个问题，按三种提问顺序执行。答案保持 DERIVED、DERIVED、UNKNOWN；重复查询结果一致。
- 提问前后 lifecycle snapshot 完全一致，重复提问不产生生命周期事件变化；snapshot/restore 完整一致。
- 永久档案：`experiments/NCA-2.0z-QUESTION-ORDER-15/README.md`。
- 结论仅限固定知识集与问题集，不代表开放域、并发或一般认知能力。PR #41 仍开放且未合并。


## NCA-2.0z-HISTORICAL-BOUNDARY-16 — 历史回答证据边界篡改

- 精确代码/测试 HEAD：`d686981db14367623880fc9e106054ab80992d79`。
- 测试先记录“树需要水吗？”的 DIRECT 历史回答，再加入相反证据，使后续查询成为 CONFLICT；随后将早期交互的 lifecycle-event boundary 篡改到冲突证据之后，要求 restore 拒绝该快照。
- Push CI #47137772727、PR CI #47137792878 均 success，85/85 steps，针对同一 SHA。
- 结果：恢复过程按伪造边界重建证据并重新计算历史答案，发现与保存的 DIRECT 结果不一致，因此拒绝快照。
- 永久档案：`experiments/NCA-2.0z-HISTORICAL-BOUNDARY-16/README.md`。
- 结论仅覆盖当前隔离候选和这一种边界篡改；不证明防篡改存储、可信时间、外部锚定、来源真实性、分布式一致性或一般认知能力。PR #41 仍开放且未合并。



## NCA-2.0z-HISTORICAL-BOUNDARY-16 — 测试发现缺陷已修正，精确验证完成

- 原始测试提交 `d686981db14367623880fc9e106054ab80992d79` 的新增测试未被 unittest discovery 发现；原 Push #47137772727、PR #47137792878 的绿色结果不作为该断言通过的证据。
- 中间修正提交 `7b1317f7a7cc7f1c970664ae759ced8e257c5e6c` 不完整；最终修正提交 `eee10032b188996bfc98140a82e40e17a0a61807` 恢复方法声明，并将测试放入 `LifecycleCognitiveCycleTests`、置于 main guard 之前。
- 修正后的测试名：`test_restore_rejects_historical_boundary_shift_across_later_conflict`。
- 精确修正 HEAD 的 Push CI #47248996278 与 PR CI #47249001618 均成功，SHA 完全一致。
- 结论：测试发现缺陷已修正；该测试现在被标准测试发现机制执行，并验证 restore 会拒绝这一种越过后续冲突的伪造历史边界。原始错误及中间不完整提交均保留在永久档案中。
- 结论边界：仅验证当前隔离候选中的一个确定性篡改案例，不代表防篡改存储、可信时间、来源真实性或一般认知能力。PR #41 仍开放且未合并。


## NCA-2.0z-CORRECTION-HISTORY-17 — 纠错后的历史问答隔离

- 精确代码/测试提交：`1ea67ab80dfdc2916e3a7eebe7dfb4f4d34c98d5`。
- 新增测试 `test_correction_preserves_historical_answer_and_rebinds_new_answer`：纠错前旧问题为 DIRECT，证明绑定旧 evidence ID；纠错后旧问题变为 UNKNOWN；新问题为 DIRECT，且只引用 replacement evidence ID。
- Snapshot/restore 后历史状态保持 DIRECT/UNKNOWN/DIRECT；原始历史回答仍绑定旧 evidence ID，新回答仍只绑定替换 ID。
- Push CI #47255339027 与 PR CI #47255347082 均 success，且验证同一精确 SHA。
- 永久档案：`experiments/NCA-2.0z-CORRECTION-HISTORY-17/README.md`。
- 结论仅覆盖一个确定性纠错与历史记录场景，不代表自主事实发现、真实世界纠错、通用语言理解或大规模训练能力。PR #41 仍开放且未合并。


## NCA-2.0z-CONTINUOUS-CORRECTION-18 — 连续纠错链与历史证据谱系

- 精确测试提交：`90269ac67a7b3a8435a55d35265d2bf70998b308`；新增 `test_two_consecutive_corrections_preserve_full_evidence_lineage`。
- 线性纠错 A→B→C 后，A、B 均为 SUPERSEDED 并分别指向其替代记录；C 为 ACTIVE。当前查询只引用 C。
- 历史问答保留回答时的证据 ID 与状态；六条历史结果在 snapshot/restore 后保持 DIRECT(A)、UNKNOWN、DIRECT(B)、UNKNOWN、UNKNOWN、DIRECT(C)。
- 事件序列为 OBSERVED、CORRECTED、CORRECTED；篡改 A.superseded_by 且不修改事件账本时，restore 拒绝不一致快照。
- Push CI #47258513800 与 PR CI #47258521253 均 success，且针对同一精确 SHA。
- 永久档案：`experiments/NCA-2.0z-CONTINUOUS-CORRECTION-18/README.md`。
- 结论仅覆盖当前隔离符号候选中的线性、显式、连续两次纠错；不证明自主事实发现、现实真伪判断、并发分支一致性、一般语言学习、神经基础模型或大规模训练能力。PR #41 仍开放且未合并。


## 2026-12-04 — NCA-3.0 从学习到解决问题的认知方法模型（研究方向基线）

- 新建独立研究分支 `research/nca-3-0-learning-to-solution-model`，起点为 NCA-2.0z PR #41 当前 HEAD `4eaf754d4632156ecf53c2c0a0acb02b9b94dd5c`；不修改、不合并 PR #41。
- 新增设计提案 `docs/NCA_3_0_LEARNING_TO_SOLUTION_MODEL.zh-CN.md`，定义 NCA 的目标为完整的“经验学习→概念形成→知识建模→推理→规划→行动→验证纠错→能力沉淀与迁移”方法模型。
- 明确区分现有基础：2.0x/2.0y 有限符号推理；2.0z 证据生命周期与显式纠错；既有数值概念学习实验。它们均不等同于完整的自主学习与问题求解能力。
- 提出 H1-H5 可证伪研究假设，并设计第一项实验 NCA-3.0-LEARNING-01：普通 CPU 节点从不含目标规则的有限观察中形成可解释概念，处理反例与未知样本，将概念包迁移到干净节点，并在 held-out 新组合上测试。
- 研究协议要求设置记忆、固定规则和通用学习器基线，检查数据泄漏，报告泛化、未知拒绝、迁移保持率、时间、内存、存储与通信成本。
- 当前仅完成方向与协议提案；没有实现学习器，没有运行学习实验，没有证明核心假设。下一步先冻结数据生成器、泄漏检查和评估协议，再实现最小学习器。
- 所有失败实验继续按永久实验档案规则保留；PR #41 仍开放且未合并。


## 2026-12-04 — NCA-3.0-LEXICON-01 双语词汇记忆最小基线

- 新增离线模块 `nca/lexical_learning.py`，读取结构化中英词条，支持中文/英文词条双向映射、按单个汉字列出已收录组词、英文拼写拆分，以及未知词 UNKNOWN。
- 新增 NCA 自行编写的 CC0 起步数据 `data/lexicon/starter_zh_en.json`；它是小型教学词表，不是完整汉语/英语词典，也没有复制商业词典内容。
- 新增 8 项单元测试、确定性 smoke evaluator、独立实验档案和专用 GitHub Actions workflow。
- 当前定位是词汇记忆/检索基线，不是自主语言学习；它不能证明语义理解、自然语言解析、发音、语法归纳或开放词汇泛化。
- 下一阶段需扩大合法授权的词典数据，并将词义/例句中的部分信息留作 held-out，测试系统是否能从上下文学习而非直接查表。
- 当前尚未确认 GitHub Actions 结果；未向用户宣称可部署验收。分支保持独立，未合并到 PR #41 或主分支。


## 2026-12-04 — NCA-3.0-LEXICON-01 本机验证与 CI 结果补记

- 用户在普通电脑实际运行词汇 CLI，加载结果为 54 条（中文 29、英文 25）；先前记录中的 53 条为计数记录错误，现以词表文件实际解析结果及用户终端输出为准。
- 用户验证中文单字/词语查询、按显式组成列出组词、英文到中文映射、英文拼写拆分和未知词 UNKNOWN，均符合当前实现预期。
- 用户直接输入裸汉字“火”时 CLI 提示“请输入内容”；当前交互仍要求 `zh 火` 命令。此为待评估的易用性改进，不是查询引擎故障。
- 精确 HEAD `183acfe050021c56a595c66b40279e5927f73f92` 的 NCA 全仓库 PR CI #47277925084 最终 success，85/85 steps；此前专用词汇 Push CI #47277919720 与 PR CI #47277925020 均 success。
- 人工验证记录追加至 `experiments/NCA-3.0-LEXICON-01/README.md`。这些结果只验证词表加载/检索与当前 CLI 行为，不代表系统自主学会词义或理解汉英语言。


## 2026-12-04 — 用户主导的语言学习任务目标明确

- 用户明确 NCA 部署后的核心交互：用户可以直接说“学习中文”，也可以给系统一篇文章，让系统自行处理文章内容，逐层学习字、词、句，并逐步理解篇章内容。
- 新增研究设计 `docs/NCA_3_0_USER_DIRECTED_LANGUAGE_LEARNING.zh-CN.md`：定义自然语言学习任务入口、长期课程任务、文章摄取、字符/分词/词义/句法/篇章候选、原文证据定位、反例与 held-out 测试、学习报告及能力版本管理。
- 明确“学习中文”是长期任务，不是一次导入词典；文章摘要不等于学会文章中的语言规律；分词/句法/语义工具输出不得冒充 NCA 自主学习。
- 研发顺序：LEXICON-02 上下文概念归纳 → ARTICLE-01 文章结构与证据抽取 → ARTICLE-02 词义/句义假设与新句验证 → ARTICLE-03 篇章理解 → LANGUAGE-01 持续课程 → SOLUTION-01 学以致用。
- 本提交只冻结用户目标和研究约束，未实现文章学习器，未宣称 NCA 已能自主学习中文。


## NCA-3.0 — Cognition and Learning foundations (new baseline)

- Exact design commit: fc4275120778544966bb08d9ffcf4a3f79465149.
- New document: `docs/NCA_3_0_COGNITION_AND_LEARNING_FOUNDATION.zh-CN.md`.
- Core decision: Cognition and Learning are the two domain-general foundations. Domain tasks (Chinese, English, mathematics, article reading, practical problem solving) supply goals and materials; they must not be hard-coded as separate knowledge-filled systems.
- Separation: learning protocol = how to learn; task = what the user wants learned; materials/experience = where evidence comes from. System-level learning instructions establish process discipline, not actual capability.
- Proposed first gates: COGNITION-FOUNDATION-01 → LEARNING-PROTOCOL-01 → LEARNING-CYCLE-01 → LEXICON-02 → ARTICLE-01/02 → TRANSFER-01.
- This is a design baseline only. No general cognition/learning cycle has been implemented; no autonomous language learning or large-scale training is claimed.
- NCA-3.0 PR #42 remains Draft/open/unmerged. NCA-2.0z PR #41 remains open/unmerged. No merge performed.
\n\n## NCA-3.0-COGNITION-FOUNDATION-01 — 原始观察与候选表示边界\n\n- 首个原型已提交：`nca/cognition.py`，包含 Observation、Representation、CognitiveRecord。\n- 原始内容独立保存；SHA-256 用于检测内容篡改；候选表示必须引用原始观察和精确 Unicode code-point 字符区间；状态固定为 CANDIDATE。\n- 相同内容来自不同 observation/source 时分别保留；内容哈希相同不代表来源独立。\n- 快照恢复严格校验 schema、字段、引用与哈希。\n- 测试文件：`tests/test_cognition.py`；实验档案：`experiments/COGNITION-FOUNDATION-01/README.md`。\n- 本原型不负责自动抽取实体/概念，不证明语言理解、事实判断或自主学习。测试和 CI 尚待本轮最新 HEAD 验证。\n

## 2026-12-04 — COGNITION-FOUNDATION-01 CI failure archived and corrected

- Full-repository PR CI run #47285306367 failed on exact HEAD `282c876ede4f1cbf8031e18457019e059df4a474`: 527 tests ran, one failure in duplicate representation ID conflict handling. Dedicated lexical Push/PR workflows passed.
- Failure preserved permanently in `experiments/COGNITION-FOUNDATION-01/CI-FAILURE-01.md`.
- Fix commit `ef3560414bc29afb55f5378b9df8333bc6ffd271`: check an existing representation ID before validating a changed payload; identical retries remain idempotent, conflicting reuse is rejected, unseen IDs still undergo full validation.
- Latest CI status is pending verification; no claim of full-suite success is made yet. PR #42 remains Draft/open/unmerged; PR #41 remains open/unmerged.


## 2026-12-04 — COGNITION-FOUNDATION-02 候选结构发现协议

- 新增 `docs/COGNITION_FOUNDATION_02_CANDIDATE_DISCOVERY.zh-CN.md`，冻结从原始观察自动提出重复片段/上下文结构候选的首轮实验协议。
- 发现器只读取原始观察和通用参数；隐藏生成标签仅供隔离 evaluator 使用。输出保留原文 span、竞争/重叠候选并保持 CANDIDATE。
- 设计频率基线、上下文候选发现器、负控制、歧义控制、held-out 新组合和资源成本指标。
- 该文件是协议，不是算法实现或实验结果。按协议要求，FOUNDATION-01 全仓库 CI 通过前不进入 FOUNDATION-02 算法实现。


## 2026-12-04 — COGNITION-FOUNDATION-02 首轮实现与测试修正

- 新增 `nca/candidate_discovery.py`：对原始 Observation 枚举连续子串，发现达到重复阈值的表面模式，保留全部重叠位置、source/observation provenance、精确 span、左右字符上下文统计，输出始终为 CANDIDATE。
- 新增 `tests/test_nca3_candidate_discovery.py`、`experiments/run_cognition_foundation_02.py`、`tests/test_cognition_foundation_02.py` 和专用 workflow `.github/workflows/nca-3.0-cognition-foundation-02.yml`。
- 新增实验档案 `experiments/COGNITION-FOUNDATION-02/README.md`。
- 重要边界：当前算法就是重复子串频率基线；上下文仅作为诊断字段，尚未参与候选筛选，也没有证明上下文带来收益。
- 首轮测试失败（run #47291824068，538 项中 1 项）：测试配置 context_window=1 却断言两字符上下文。永久记录在 `experiments/COGNITION-FOUNDATION-02/CI-FAILURE-01.md`，修正为窗口 2 的新提交 `fbfcf32e190e59d59e395f678439c599fd9a3579`。
- 修正后的 CI/实验待完成；不宣称算法测试通过。PR #42 保持 Draft/open/unmerged。


## 2026-12-04 — FOUNDATION-02 基线结果与独立观察支持约束

- 首轮专用 workflow run `47292144728` 成功，11 项候选测试 + 3 项 evaluator 隔离测试通过，实验脚本完成。
- 首轮质量结果不理想：训练 precision 0.2995 / recall 1.0 / F1 0.4610；held-out precision 0.3441 / recall 1.0 / F1 0.5120；打乱字符负控制仍出现 51 个候选、107 次出现。详见 `experiments/COGNITION-FOUNDATION-02/BASELINE-RESULT-01.md`。
- 新增独立观察支持阈值 `min_distinct_observations`，要求候选至少在 N 条不同 observation 中出现；新增阈值 2..6 的 train/held-out/negative-control sweep。
- 该过滤只证明跨观察复现，不是语义理解。新一轮 CI 结果待完成。


## 2026-12-04 — FOUNDATION-02 独立观察阈值扫描与第二次 CI 失败

- 已加入 `min_distinct_observations`，按候选出现于多少条不同 observation 进行过滤；实验扫描阈值 2、3、4、5、6。
- 这不是语义上下文理解，而是跨观察复现约束。
- 新增永久失败档案 `experiments/COGNITION-FOUNDATION-02/CI-FAILURE-02.md`：测试仍导入已删除的 `CONFIG` 常量，因 evaluator 改为动态阈值配置导致 ImportError。已在提交 `9937a74f4f2051e83ef258d56e537a92e4496c31` 更新测试导入和阈值断言。
- 修复后专用 workflow 正在运行；最新全仓库 CI 状态仍需核验。


## 2026-12-04 — FOUNDATION-02 独立观察阈值扫描结果

- 专用 workflow run `47292589470`（提交 `9937a74f4f2051e83ef258d56e537a92e4496c31`）成功：候选发现测试、评估器隔离测试和受控合成实验均通过。
- 阈值扫描结果永久归档：`experiments/COGNITION-FOUNDATION-02/SUPPORT-SWEEP-RESULT-01.md`。
- 阈值 5：train P/R/F1=0.4764/1.0/0.6454；held-out=0.8421/1.0/0.9143；负控制候选 0。
- 阈值 6：train=0.6194/1.0/0.7649；held-out=0.9368/0.9271/0.9319；负控制候选 0。
- 训练精度明显低于 held-out，说明数据生成分布和阈值敏感性仍是风险。暂不设定通用默认阈值；下一轮检验来源依赖、模板重复和分布漂移。
- 最新全仓库 CI 仍在运行，等待最终 HEAD 的完整状态。


## 2026-12-04 — FOUNDATION-02 来源多样性压力实验

- `nca/candidate_discovery.py` 新增 `min_distinct_sources` 过滤维度，候选必须满足最少不同 source_id 数量。
- 新增 `experiments/run_cognition_foundation_02_source_diversity.py` 和 `tests/test_cognition_foundation_02_source_diversity.py`，在 8 个合成 source 分区、训练/held-out、打乱负控制上扫描来源阈值 1..8。
- 专项 workflow 已纳入来源多样性测试和实验。
- 协议文件：`experiments/COGNITION-FOUNDATION-02/SOURCE-DIVERSITY-01.md`。所有 source 分区仍由一个生成器产生，不能称为独立现实来源。
- CI 状态待本轮 workflow 完成。


## 2026-12-04 — FOUNDATION-02 来源多样性实验结果

- 专用 workflow run `47293081738` 成功：raw candidate tests、evaluator tests、source diversity tests 及两个受控实验全部通过。
- 结果归档：`experiments/COGNITION-FOUNDATION-02/SOURCE-DIVERSITY-RESULT-01.md`。
- 来源阈值 5 在该合成 seed 下 train P/R/F1=0.7164/1.0/0.8348，held-out=1.0/1.0/1.0；阈值 6 held-out recall 降至 0.8958；阈值 7/8 明显过度过滤。
- 这 8 个 source_id 是同一生成器产生的合成分区，不是独立现实来源。该结果不支持普适阈值或事实独立佐证结论。
- 下一步测试必须包含复制模板、同源伪装、多生成器/生成机制、held-out motif family 与来源分布漂移。


## 2026-12-04 — FOUNDATION-02 完全复制来源伪装控制

- CandidateOccurrence 新增 `content_sha256`，CandidateDiscoveryConfig 新增 `min_distinct_content_hashes`。
- 目的：防止同一份字节级相同内容通过更换 observation_id/source_id 伪装成多来源支持。
- 新增测试：5 个不同 claimed source ID 但内容完全相同的副本，在 content hash diversity=2 时必须被拒绝。
- 此机制不识别改写、近重复、模板复制、共同作者或协同生成。它只是精确复制防护，不代表真正来源独立。
- 新代码及专用 workflow 正在验证。


## 2026-12-04 — FOUNDATION-02 完全复制来源伪装实验结果

- 专用 workflow run `47293475381` 成功：8 个不同 observation_id/source_id、相同文本内容的副本，在 content-hash 支持阈值 2 下被拒绝；未启用哈希多样性约束时可产生候选。
- 结果归档：`experiments/COGNITION-FOUNDATION-02/COPY-ATTACK-RESULT-01.md`。
- 结论仅限字节级完全复制防护，不识别改写、近重复、共同模板、共享作者或协同生成。内容哈希不是来源认证。
- 下一轮要测近重复/模板复制与来源家族，而不是仅增加 source_id 数量。


## 2026-12-04 — FOUNDATION-02 近重复内容家族实验

- `nca/candidate_discovery.py` 新增字符 shingle Jaccard 近重复分组：完整 Observation 被映射到 content family（连通分量），候选可要求至少跨越 N 个内容家族。
- 配置新增 `min_distinct_content_families`、`near_duplicate_jaccard_threshold`、`near_duplicate_shingle_size`。
- 新增测试覆盖：近重复副本不能伪造内容家族多样性；字面差异较大的独立控制材料仍能保留共同候选。
- 新实验 runner：`experiments/run_cognition_foundation_02_near_duplicate.py`；协议 `experiments/COGNITION-FOUNDATION-02/NEAR-DUPLICATE-01.md`。
- 已纳入专用 workflow，结果待 CI。
- 风险：共享模板误合并、低字面重叠改写漏检、连通分量传递链式合并。此方法不是语义去重或来源认证。


## 2026-12-04 — FOUNDATION-02 近重复内容家族实验结果

- 专用 workflow run `47294165078` 在提交 `7af00015a06907a2b6844b4a721ebcb876a23c92` 上通过：原始候选发现测试、来源/哈希压力测试、近重复评估器和近重复实验均成功。
- 近重复攻击：不启用内容家族约束时产生 17 个候选；启用约束后为 0；目标片段 common 从被发现变为被过滤。
- 独立控制：低相似度的 alpha-common-111 / omega-common-999 保留 common 候选。
- 结果档案：`experiments/COGNITION-FOUNDATION-02/NEAR-DUPLICATE-RESULT-01.md`。
- 该结果只支持两个受控 fixture，不代表语义改写检测、来源认证或真实性判断。共享模板误合并、低相似度改写漏检、传递链式合并仍需压力测试。
- 最新全仓库 NCA CI run `47294165110` 仍在运行；查询时 4/84 steps 完成，未见失败。


## 2026-12-04 — FOUNDATION-02 内容家族反例实验

- 新增 `experiments/run_cognition_foundation_02_content_family_adversarial.py` 与对应测试，覆盖三种已知失败：共享模板导致不相关文档误合并；低字面重叠改写无法聚为同一族；A-B、B-C 相似但 A-C 不相似时，连通分量仍会链式合并。
- 这些是预期复现的失败案例，不是模型能力成功。评估器持有隐藏关系说明，发现器只看到原文与 source_id。
- 协议：`experiments/COGNITION-FOUNDATION-02/CONTENT-FAMILY-ADVERSARIAL-01.md`。
- 已纳入专用 workflow，等待 CI。


## 2026-12-04 — FOUNDATION-02 内容家族反例实验结果

- 专用 workflow run `47294469507` 在提交 `1ff2510a0ccded24224faa29690e11c4bdb50d88` 上成功，三类反例全部按预期复现。
- 共享模板：不相关文档被合并为 1 个家族，导致共同候选被过滤。
- 低重叠改写：评估器认为相关的两段文本仍被分成 2 个家族。
- 传递链：A-B、B-C 相似导致 A/B/C 合并，远端端点也被错误归并。
- 结果归档：`experiments/COGNITION-FOUNDATION-02/CONTENT-FAMILY-ADVERSARIAL-RESULT-01.md`。
- 这些测试“通过”表示失败模式被成功复现并留档，不表示算法解决了这些问题。


## 2026-12-04 — COGNITION-FOUNDATION-03 竞争性假设记录

- 新增 `nca/hypotheses.py`：Hypothesis 保存 question_id、claim、prediction、scope，状态强制 CANDIDATE；HypothesisEvidence 关联已知 observation，区分 SUPPORTS、CHALLENGES、LIMITS；HypothesisRecord 支持追加式存储、同 ID 幂等、冲突拒绝、引用校验和严格快照恢复。
- 同一 question_id 允许多个候选假设并存；支持证据与挑战证据可以同时存在，不计算置信度、不自动选赢家。
- 新增 `tests/test_hypotheses.py` 与专用 workflow `.github/workflows/nca-3.0-cognition-foundation-03.yml`。
- 协议：`experiments/COGNITION-FOUNDATION-03/README.md`。
- 当前实现是证据记录基础设施，不是自主提出假设、主动实验选择或真伪判断能力；CI 待验证。


## 2026-12-04 — FOUNDATION-03 区分性检验排序

- 新增 `nca/active_testing.py`：基于候选假设对不同预测结果的数量，排序调用者预先提供的 TestProposal；排除已执行 test_id，要求每个假设都有且只有一个预测。
- 新增 `tests/test_active_testing.py`，覆盖强/弱/无区分力检验排序、已执行检验排除、缺失预测和错误问题引用。
- 专用 workflow `nca-3.0-cognition-foundation-03.yml` 已增加该测试。
- 严格边界：检验方案和预测均由调用者提供；算法不生成检验、不验证预测、不执行实验、不观察结果、不更新假设证据。只是一种可复现的区分性排序原语。


## NCA-3.0 COGNITION-FOUNDATION-04（进行中）

- 已新增 `nca/learning_episode.py`：将竞争假设、区分性测试排序、外部环境回调和追加式证据记录组成有预算上限的 episode。
- 已新增 `tests/test_learning_episode.py`：覆盖证据极性、无区分测试时保留未知、预算上限和环境 test_id 校验。
- 已更新 FOUNDATION-03 workflow 纳入 episode 测试；实验协议归档于 `experiments/COGNITION-FOUNDATION-04/README.md`。
- 当前仍是调用者提供假设/预测/测试的受控闭环原语，不是自主假设生成或开放域自主学习。CI 状态以当前 HEAD 对应的最新 run 为准。


### COGNITION-FOUNDATION-04 第二阶段（隐藏规则环境）

- 新增 `nca/controlled_environment.py`：评估端持有隐藏规则，学习端通过 test_id 执行受控探针，只收到原始 Observation 和 outcome。
- 新增 `tests/test_controlled_environment.py`：分别验证 parity / constant 两种隐藏规则导致的证据极性反转，以及未知/重复测试和非法输出拒绝。
- `EpisodeReport` 现在保留完整原始 Observation；同 observation_id 不允许映射到不同内容，避免证据引用与原始材料脱节。
- 该隔离仅是实验 API 边界，不是同进程 Python 安全沙箱。假设与预测仍由夹具提供；尚未实现自主假设生成。


## NCA-3.0 COGNITION-FOUNDATION-05 — bounded learner-generated hypotheses

- Branch: `research/nca-3-0-learning-to-solution-model`; implementation started from HEAD `6f01d4aaed036682a584b78b290d70dd7b3106a1`.
- Added `nca/induction.py`: from raw numeric input/output examples, enumerate fitting modulo-residue maps and one-cut threshold maps; derive discriminating proposals from rule prediction differences.
- Added `tests/test_induction.py`, `experiments/run_cognition_foundation_05.py`, experiment archive `experiments/COGNITION-FOUNDATION-05/README.md`, and dedicated workflow `.github/workflows/nca-3.0-cognition-foundation-05.yml`.
- Controlled training observations: 1→B, 2→A, 4→A. Learner grammar (max_modulus=2) derives modulo-2 and threshold-1 candidates; probe 3 separates their predictions.
- Evaluator keeps parity or threshold rule hidden from learner; two worlds should reverse SUPPORTS/CHALLENGES evidence.
- Critical limit: rule grammar is researcher-defined and narrow; input is integer/output is discrete string; no open-domain or natural-language induction claim. One probe is a controlled demonstration only.
- CI is triggered by the commits and must be checked on the exact latest HEAD before reporting validation. All PRs remain unmerged.


### FOUNDATION-05 exact experiment result

- Exact tested implementation commit: `6fcd2b6b51f7ce1bd86e239cfe778aa040c29bd4`.
- Push workflow run `47297760143`: completed success; focused tests 7/7 and end-to-end learner-generated hypothesis experiment passed.
- Result archive: `experiments/COGNITION-FOUNDATION-05/RESULT-01.md`.
- First runner import failure preserved: `experiments/COGNITION-FOUNDATION-05/CI-FAILURE-01.md`; fixed by setting `PYTHONPATH=.`.
- This result is restricted to researcher-defined modulo-2 / one-cut threshold grammar and one controlled held-out probe. Full NCA CI and PR CI on the latest documentation HEAD must still be checked separately.


## NCA-3.0 COGNITION-FOUNDATION-06 — adversarial diagnostics

- Added `nca/induction_evaluation.py` to report candidate count, prediction coverage, accuracy among covered predictions, and per-rule/per-case outputs without mutating learner state.
- Added `tests/test_induction_evaluation.py`, `experiments/run_cognition_foundation_06.py`, archive `experiments/COGNITION-FOUNDATION-06/README.md`, and dedicated workflow `.github/workflows/nca-3.0-cognition-foundation-06.yml`.
- Adversarial cases: shifted held-out inputs; hidden output outside the hypothesis grammar; unobserved residue/partial prediction coverage; one contradictory training label that empties the exact-fit candidate set.
- The evaluation explicitly separates coverage from correctness; UNKNOWN is not counted as correct.
- This round diagnoses FOUNDATION-05 limitations; it does not fix noise robustness or open-world induction. CI must be checked on exact latest HEAD.


### FOUNDATION-06 exact result and failure archive

- Exact tested HEAD: `50b11e29fde45a4a72b2a0043a64429fdcfc4e3f`; Push run `47310551742` completed all focused tests (5/5) and adversarial runner successfully.
- Results: shifted parity inputs accuracy 5/8 (0.625) at 100% coverage; out-of-grammar output C had 0/2 correct at 100% coverage; unobserved partition had 0% coverage and preserved UNKNOWN; one contradictory label reduced exact-fit candidates from 2 to 0.
- Permanent result: `experiments/COGNITION-FOUNDATION-06/RESULT-01.md`.
- Initial wrong-branch integration failure retained in `experiments/COGNITION-FOUNDATION-06/CI-FAILURE-01.md`; evaluator copied to research branch in commit `6aa1caa620e115e651ef620356e0d523ea3cbed3`.
- This is diagnostic evidence only; no robustness algorithm was added. Latest documentation HEAD CI must be rechecked after archive updates.


## NCA-3.0 COGNITION-FOUNDATION-07 — mismatch-budgeted candidate induction

- Added `nca/noise_tolerant_induction.py`: enumerate rule mappings with an explicit maximum mismatch budget; preserve each candidate's exact mismatch observation indices.
- Unlike FOUNDATION-05 exact-fit induction, contradictory labels do not automatically erase every candidate if the explicit mismatch budget permits alternatives.
- Duplicate input values with conflicting labels are retained as distinct observations. Unobserved feature buckets remain UNKNOWN.
- Added tests, experiment runner, archive and dedicated workflow.
- No noise probability is inferred, no observation is deleted or relabeled, and no candidate is selected as winner. The tolerance budget is externally supplied. Exact-head CI pending.


### FOUNDATION-07 exact experiment result

- Push run `47311134715` on exact tested HEAD `6a5e23754381f367f0a877bdd0f77ff7dc838035`: success; 7/7 focused tests and experiment runner passed.
- On training 1→B, 2→A, 4→B, strict mismatch budget 0 yields 0 candidates; explicit budget 1 preserves 6 competing candidates, each with exactly one mismatch.
- Result archive: `experiments/COGNITION-FOUNDATION-07/RESULT-01.md`.
- No winner selected; no observation deleted or relabeled; noise budget remains externally specified.
- PR workflow and full NCA CI on the newest archive HEAD remain pending verification.


## NCA-3.0 COGNITION-FOUNDATION-08 — evidence-driven candidate revision

- Added `nca/candidate_revision.py`: immutable candidate identity/model version/scope, append-only evidence events, and deterministic per-candidate revision chains.
- Prediction matches append SUPPORTS; mismatches append CHALLENGES; mixed evidence yields CONFLICTED. Prior revisions and raw observations remain intact.
- Exact event retries are idempotent; conflicting event-ID reuse and unknown candidate references are rejected. Snapshot restore replays the event log.
- Added focused tests, controlled evaluator, archive, and dedicated workflow `nca-3.0-cognition-foundation-08.yml`.
- This is a bounded event-lifecycle prototype. Statuses describe prediction agreement within recorded tests, not truth or VERIFIED. In-memory only; no distributed persistence or tamper resistance.
- Exact-head CI must be checked after all documentation updates. PR #42 remains open/unmerged; no merge performed.


### FOUNDATION-08 exact implementation and experiment result

- Exact result HEAD before this state-log amendment: `5c951757eecb6c2afeb62ca046b6dd332e42e75f`.
- Dedicated Push run `47314939262` and PR run `47314947323` both completed successfully; each ran all 8 focused tests and the end-to-end experiment.
- Two induced candidates (modulo-2 and threshold-1) each received one SUPPORTS and one CHALLENGES event; both ended CONFLICTED with 3 revisions apiece. Four raw-observation-linked evidence events were retained; snapshot replay was identical; no winner selected.
- Result: `experiments/COGNITION-FOUNDATION-08/RESULT-01.md`.
- Full NCA CI PR run `47314947225` was in progress at the time of result recording (4/84 steps complete, no failures observed). Do not claim full-suite success until a completed result is checked on the final HEAD.



## NCA-3.0 LEARNING-PROTOCOL-01 — generic learning task protocol

- Added `nca/learning_protocol.py`: separates immutable protocol/version/stages, user task objective/scope, and source Observations.
- Append-only task events support material attachment, caller-recorded stages, pause/resume, block/unblock, and close. Evidence references must point to attached observations. Resume restores the previous OPEN/ACTIVE state.
- Added 11 lifecycle tests, a controlled protocol experiment, dedicated workflow, and research archive.
- Strict boundary: this is orchestration/event bookkeeping only. It does not parse natural-language intents, understand material, generate hypotheses/tests, or establish mastery. CLOSED means task process closed, not learned.
- Next proposed milestone: LEARNING-CYCLE-01, integrating existing cognition/hypothesis/testing/revision primitives into a bounded resumable loop.

- Dedicated PR workflow run `47316356802` passed on implementation HEAD `7951ff03466eb98511052a9067fe12bfa52b02e1`; result archived at `experiments/LEARNING-PROTOCOL-01/RESULT-01.md`. At result-recording time Push run `47316350440` was queued and full NCA CI PR run `47316356621` was in progress; check final documentation HEAD before claiming full validation.


## NCA-3.0 — LEARNING-CYCLE-01 (implementation opened)

- Added nca/learning_cycle.py: raw Observation ingestion, explicit tabular task adapter, bounded finite-grammar induction, discriminating probe ranking, injected environment execution, and append-only candidate revision evidence.
- Added focused tests, controlled parity experiment, and dedicated CI workflow.
- This is a bounded numeric end-to-end integration, not semantic language learning. The grammar/parser/probe bounds are designer-specified; the environment is external and not truth-verified.
- One-shot cycle only; persistent pause/resume/checkpoint composition is not yet implemented.
- Validation must be reported against the exact final HEAD after Push and PR workflows complete. PR #42 remains open/unmerged.


## NCA-3.0 — LEARNING-CYCLE-02 (resumable execution)

- Added `nca/resumable_learning_cycle.py`: ACTIVE/PAUSED/COMPLETED lifecycle, JSON-compatible checkpoint, strict restore validation, explicit environment reinjection, and deterministic continuation.
- Added tests for pause/restore/resume equivalence, terminal idempotence, invalid checkpoint rejection, observation hash tampering, and state transitions.
- Added LEARNING-CYCLE-02 controlled parity experiment and dedicated CI.
- This is checkpoint/replay in memory/serialized data only, not durable storage, distributed consensus, or cryptographic tamper-proofing. The numeric grammar and external environment boundaries remain unchanged.
- Exact-head Push, PR, and full NCA CI results must be checked before declaring this milestone validated. PR #42 remains unmerged.


## NCA-3.0 LEARNING-CYCLE-03 — incremental material ingestion

- Added `nca/incremental_learning_cycle.py`: new labelled observations append without mutating initial material; existing candidates receive SUPPORTS/CHALLENGES events when they predict; uncovered feature buckets are separately recorded as UNKNOWN.
- Newly induced candidate identities are added to the ledger; old candidates are never removed. Duplicate identical observation IDs are idempotent; conflicting ID reuse is rejected.
- Snapshot stores initial and incremental raw observations, rule definitions, ledger and assessments. Restore rebuilds by deterministic replay and requires exact snapshot equality.
- Added focused tests, a controlled runner, dedicated CI and experiment archive under `experiments/LEARNING-CYCLE-03/`.
- Scope remains a designer-bounded numeric grammar with externally supplied labels. No natural-language understanding, truth verification, winner selection, neural training or distributed persistence is claimed.
- Exact-head validation pending; PR #42 remains Draft/open/unmerged.


## NCA-3.0 LEARNING-CYCLE-03 — incremental material ingestion

- Added `nca/incremental_learning_cycle.py`: accepts new labelled observations after initial induction; preserves initial and incremental raw materials.
- Each existing candidate is assessed against each new observation. Covered predictions append SUPPORTS/CHALLENGES; uncovered feature buckets are recorded separately as UNKNOWN.
- Newly discovered mapping variants receive distinct candidate identities; old candidates and histories are retained. Duplicate identical observation retry is idempotent; conflicting ID reuse is rejected.
- Checkpoint restore deterministically replays the full material sequence and compares the reconstructed snapshot exactly.
- Added 7 focused tests, controlled runner, dedicated workflow and permanent archive. Exact implementation HEAD `07dc1bf3829f3d22b3cc255e6a89fa48b86f39f1`: dedicated Push `47339523790` and PR `47339534103` passed; full NCA CI PR `47339534091` was pending at the time of this entry.
- Three earlier failures and their corrections are preserved as `CI-FAILURE-01.md` through `CI-FAILURE-04.md`; no failure was overwritten. Scope is finite numeric rules with externally supplied labels, not natural-language understanding or truth verification.


## NCA-3.0 ARTICLE-LEARNING-01 — raw article observation

- Added `nca/article_learning.py`: preserve full raw article Observations; split with an explicitly limited punctuation/line-break heuristic; preserve exact Unicode offsets; discover repeated surface substrings across sentence units; map every occurrence back to original article spans with source, sentence, local context and sentence hash.
- Candidate status remains CANDIDATE and evidence kind remains REPEATED_SURFACE_PATTERN. No dictionary, labels, tokenizer, external LLM or semantic parser is used.
- Added tests, controlled Chinese article runner, dedicated workflow and archive under `experiments/ARTICLE-LEARNING-01/`.
- Limits: repeated character strings are not necessarily words or concepts; sentence splitting is heuristic; no syntax/semantics/fact extraction/truth verification is claimed. Exact-head validation pending. PR #42 remains Draft/open/unmerged.


## NCA-3.0 ARTICLE-CONTEXT-01 — exact context variation

- Added `nca/article_context.py`: groups each repeated surface candidate's occurrences by exact local left/right character context; context IDs are deterministic; same-candidate analyses can be compared to identify added/removed context groups and occurrence deltas.
- Appending a third article adds new context groups while retaining all previous groups. The module explicitly reports `CONTEXT_VARIATION_ONLY` and `UNDETERMINED`; it does not infer word senses, semantic roles, syntax, truth, or semantic difference.
- Added 6 focused tests, controlled runner and archive under `experiments/ARTICLE-CONTEXT-01/`. On implementation HEAD `d7eaa6da458512d036ed60c14aad98b2ff6f6e29`, dedicated Push run `47342947516` passed: 6/6 tests and runner completed. Final docs HEAD PR/full NCA checks pending.
- Fixture: “苹果” appears 4 times in 4 exact context groups; after a new article it appears 6 times in 6 groups, with 2 new groups and 0 removed groups. This is surface-context variation only, not evidence of sense disambiguation.


## NCA-3.0 ARTICLE-QUESTION-01 — evidence-linked research questions

- Added `nca/question_generation.py`: generates a bounded `CROSS_SOURCE_CONTEXT_REPLICATION` question when a surface candidate has at least two exact context groups. Question records link context IDs, article IDs and source IDs; generated questions stay `UNANSWERED` and `OBSERVATION_ONLY`.
- Added append-only `ResearchQuestionLedger`: deterministic IDs, idempotent retries, conflicting-ID rejection, JSON-compatible snapshot and deterministic restore.
- Added 6 focused tests, controlled runner and `experiments/ARTICLE-QUESTION-01/` archive. Initial CI failure `47344277237` is preserved in `CI-FAILURE-01.md`; it exposed tuple/list serialization mismatch and was fixed separately.
- This is deterministic template selection from structural variation, not open-ended curiosity, semantic understanding, answer generation, hypothesis induction or autonomous experiment execution. Final-head CI status is pending.


## NCA-3.0 ARTICLE-QUESTION-VALIDATION-01 — conservative new-material checks

- Research questions now retain exact left/right context signatures as well as context IDs and source/article provenance.
- Added `nca/question_validation.py`: checks those signatures against caller-supplied new raw articles. Exact matches from sources absent in the original question are `REPLICATED_IN_NEW_SOURCE`; matches only from original sources are `SAME_SOURCE_ONLY`; missing matches are `NOT_OBSERVED`. New signatures are preserved separately.
- **Absence is never treated as falsification or counterevidence.** The checker does not infer meanings or truth. Source IDs are caller-provided labels, not independently authenticated source identities.
- Added 6 focused tests and a controlled runner/archive under `experiments/ARTICLE-QUESTION-VALIDATION-01/`. Focused Push run `47345165612` passed 12/12 tests and runner: 1 of 4 baseline context groups replicated in new source, 3 not observed, 1 novel context, no absence-based falsification. Final PR/full NCA checks pending.
- CI failure `47345070328` preserved as `CI-FAILURE-01.md`: a test expected a one-character context but the configured window correctly produced two characters; fixture corrected separately.


## NCA-3.0 QUESTION-TO-HYPOTHESES-01 — evidence-linked question bridge

- Added `nca/question_hypothesis_bridge.py`: validates that caller-supplied hypotheses belong to one article-derived ResearchQuestion, preserves question/candidate/context/source provenance, validates complete prediction coverage through the existing active-testing ranker, and returns a planning-only ranked proposal set.
- The bridge does not generate hypotheses, claims, predictions, test proposals or answers; it does not execute tests, verify truth, or promote hypotheses. All hypotheses remain CANDIDATE.
- Controlled fixture uses two explicitly bounded operational alternatives for whether one exact context signature occurs in one supplied finite batch. NOT_OBSERVED in that batch is not global falsification and says nothing about semantic meaning.
- Added 5 focused tests, controlled runner, dedicated workflow, and permanent archive under `experiments/QUESTION-TO-HYPOTHESES-01/`.
- Implementation commits: `9e606e7` bridge, `046c125` tests, `0a84d3c` runner, `6a4b7aa` README, `1600cda` initial result, `1ad2eaa` workflow. Initial test-fixture failure run `47350742325` is preserved in `CI-FAILURE-01.md`; corrected fixture commit `166711a` reached the intended missing-ID validation branch. Exact-head dedicated Push run `47350973132` and PR run `47350979079` both passed (6/6 focused tests plus controlled runner). Full NCA PR CI run `47350979125` was still running at the time of this update.
- Prior ARTICLE-QUESTION-VALIDATION-01 exact HEAD `344f8d2c170475627a91787087608eba249b307f` passed full NCA PR CI run `47345360972`; the dedicated question validation/generation and other scoped PR workflows on that SHA also completed successfully. This does not validate the new bridge commits.
- PR #42 remains Draft/open/unmerged. No merge performed.


## NCA-3.0 QUESTION-TO-HYPOTHESES-02 — bounded structural hypothesis generation

- Added `nca/structural_hypothesis_generation.py`: generates candidate local character-context regularities from the exact context signatures already attached to an article-derived ResearchQuestion.
- Finite grammar v1 contains LEFT_TO_RIGHT and RIGHT_TO_LEFT relations. Each generated hypothesis includes deterministic ID, exact context-ID provenance, explicit scope, and a future-occurrence prediction. It does not infer word meaning, syntax, causality, truth, or open-domain explanations.
- If an anchor maps to multiple observed outcomes, the corresponding functional rule is rejected and retained with the conflicting context IDs. If no rule is supported, output UNKNOWN; absence of future anchor occurrences is also UNKNOWN, not falsification.
- Controlled fixture: 4 context signatures for “苹果”; generated 4 structural candidate hypotheses, rejected 2 anchor patterns with observed counterexamples; all generated hypotheses remain CANDIDATE; no semantic inference, truth verification, or new-material test.
- Added 6 focused tests, controlled runner, dedicated workflow, and permanent experiment archive under `experiments/QUESTION-TO-HYPOTHESES-02/`.
- Exact implementation HEAD `7aec8429a11ea2c9c08220f3a1288b56b73ff85c`: dedicated Push run `47353986257` and PR run `47353990847` passed; logs show 6/6 tests and runner successful. Full NCA PR CI run `47353991098` was still running when this entry was prepared; do not infer its outcome.
- This is a bounded, designer-defined relation grammar whose instances are generated from evidence. It is not unrestricted autonomous theory formation. PR #42 remains Draft/open/unmerged.


## NCA-3.0 QUESTION-TO-HYPOTHESES-03 — 留出预测与挑战（实现与CI验证中）

- 新增 `nca/heldout_hypothesis_evaluation.py`：冻结训练假设后，使用独立传入的留出文章，按精确字符上下文锚点计算 SUPPORTS / CHALLENGES / MIXED_SUPPORT_AND_CHALLENGE / UNKNOWN，并保留证据 Observation ID。
- 训练来源 ID 随 StructuralHypothesisSet 保存；评估器拒绝训练来源与留出来源重叠，避免把同源材料伪装成留出集。
- 单独报告多数结果基线；基线仅作描述性比较，不在留出集上调参。
- 新增 7 项聚焦测试：匹配支持、冲突挑战、锚点缺失 UNKNOWN、留出源泄漏拒绝、重复 ID 拒绝、训练假设不受留出材料变更影响、基线报告。
- 新增 `experiments/QUESTION-TO-HYPOTHESES-03/` 和专属 workflow。
- 首次失败已保留：`CI-FAILURE-01.md`，原因是测试夹具直接构造 Observation 时缺少内容哈希；修复为统一使用 Observation.create，不覆盖原失败。
- 当前最新代码 HEAD：`9e2694a09fa1ec99e2561c62b70a6a10eee40586`；专属 Push run `47355885610` 排队中，PR / 全量 NCA CI 需在该 HEAD 完成后确认。
- 解释边界：这仍是有限字符上下文规则的留出预测测试，不等于词义理解、开放域泛化或真实来源独立性证明。
- PR #42 仍保持 Draft/Open/Unmerged；不得自行合并。


## QUESTION-TO-HYPOTHESES-03 — RESULT-02 已归档

- 实验结果：`experiments/QUESTION-TO-HYPOTHESES-03/RESULT-02.md`。
- 控制数据：2 篇训练文章 / 2 个训练来源；3 篇留出文章 / 3 个留出来源；留出材料没有进入生成阶段。
- 生成 4 个结构假设；留出评估得到 1 SUPPORTS、1 MIXED_SUPPORT_AND_CHALLENGE、2 UNKNOWN。
- 多数基线：LEFT_TO_RIGHT 0.50，RIGHT_TO_LEFT 1.00。该小样本显示基线在一个方向表现更好，不能宣称 NCA 假设生成优于基线。
- 专属 Push run `47356151596` 和 PR run `47356159980` 均成功。Full NCA PR run `47356159988` 在该结果归档时仍运行中，需单独确认。
- 两次失败 `CI-FAILURE-01.md`、`CI-FAILURE-02.md` 均保留。
- 最新分支 HEAD：`7aa9ddec1cc669291e02a29a2744995aad0e1357`；PR #42 仍 Draft/Open/Unmerged。


## QUESTION-TO-HYPOTHESES-03 — 基线方法学审计修正

- 复核发现 RESULT-02 的多数基线是从留出结果本身计算的，属于回顾性描述统计，不是公平的训练期预测基线。
- 未覆盖原记录；新增 RESULT-03 说明该问题与修正。
- `StructuralHypothesisSet` 现在在训练阶段冻结各方向多数结果；评估器只读取训练基线并在留出材料上评分。
- 新增回归测试：更换留出材料不得改变基线预测。
- 当前修正代码 CI 待确认；RESULT-02 的旧基线数值不得再作为训练/测试比较证据。


## QUESTION-TO-HYPOTHESES-04 — 跨表达形式稳健性诊断（CI 中）

- 新增 `tests/test_question_to_hypotheses_04.py`、`experiments/run_question_to_hypotheses_04.py`、专属 workflow 与实验目录。
- 冻结训练假设后，分别测试完全相同表达、标点变化、空格变化、邻接修饰语变化。
- 研究目标不是声称语义迁移，而是检查当前精确字符锚点机制在变化后是否诚实返回 UNKNOWN。
- 修正训练多数基线的实现已经完成：训练期冻结多数输出，留出集只用于评分。QUESTION-TO-HYPOTHESES-03 专项 Push `47359122223`、PR `47359130265` 成功（8/8 tests）；全量 NCA CI `47359130046` 已成功（683 tests）。
- QUESTION-TO-HYPOTHESES-04 PR run `47359694982` 排队中；全量 CI 最新 run `47359694782` 排队中。
- 最新代码 HEAD：`b7b7f5b8931d7e2bbcc87e4200cf3f50f15712ed`。PR #42 保持未合并。


## QUESTION-TO-HYPOTHESES-04 — RESULT-01 已归档

- 结果：`experiments/QUESTION-TO-HYPOTHESES-04/RESULT-01.md`。
- 4 个冻结假设；4 种留出表达：原样表达 2 SUPPORTS / 2 UNKNOWN；标点变化 4 UNKNOWN；空格变化 4 UNKNOWN；添加修饰语 1 CHALLENGES / 3 UNKNOWN。
- 专项 Push `47359912523` 成功（5/5 tests + runner）；专项 PR `47359919968` 成功。
- 首次失败 `CI-FAILURE-01.md` 保留：修饰语实验的原测试预期过严，修正后按单侧锚点仍可观测的实际结果断言。
- Full NCA CI `47359919917` 在归档时仍运行中；该 run 覆盖修正后的 04 代码。
- 结论：当前系统是精确字符上下文假设机制；标点/空格改变后无法迁移，不能宣称语义迁移。
- 最新实验代码 HEAD：`398532bdab7639e2919afb344b58a27dc3734e28`；PR #42 仍未合并。


## 最新验证补记

- QUESTION-TO-HYPOTHESES-03 基线修正的全量 NCA CI：`47359130046` 已成功，683 tests。
- QUESTION-TO-HYPOTHESES-04 初始失败的完整记录已补入同一 `CI-FAILURE-01.md`：全量 CI `47359694782` 在旧测试预期上失败；不是新缺陷。
- 修正后的 04 专项 Push `47359912523`、PR `47359919968` 均成功；全量 CI `47359919917` 仍在运行。
- 当前最新提交：`b90e2373796901ccc753512a6c187d90d83203e1`；PR #42 Draft/Open/Unmerged。


## NCA-3.0-LEXICON-02 — context-driven lexical/concept learning experiment design

- Design-only protocol added at `experiments/NCA-3.0-LEXICON-02/README.md`.
- Research question: can NCA form testable lexical-unit and lexical-to-concept candidates from raw expressions plus permitted context/interaction observations without receiving target dictionaries, segmentation labels, glosses, concept names, or held-out answers?
- The experiment explicitly separates (A) segmentation hypotheses from (B) lexical grounding hypotheses; each has separate metrics and cannot mask the other's failure.
- First implementation gate is the hidden evaluator/data generator and leakage probes only. The learner is not to be implemented until evaluator isolation is demonstrated.
- Required comparisons: lookup, frequency-only, fixed-rule, and NCA learner on identical train/held-out partitions; baseline tuning is training-only.
- Required outcomes include ambiguity/conflict retention, UNKNOWN rejection, provenance, replay consistency, adversarial leakage checks, and permanent failure archives.
- Exact documentation commit: `db9557f2f2fc9cbcba9e660f463e6f5ad6f9bb04`. The file was fetched back successfully from that exact commit.
- Push workflows observed for that commit were still in progress at the time of this amendment; no CI pass is claimed. No learner implementation or production-core change was made.


## NCA-3.0-LEXICON-02 — data generator and hidden evaluator gate opened

- Branch: research/nca-3-0-learning-to-solution-model.
- Added nca/lexicon02_fixture.py, tests/test_lexicon02_fixture.py, experiments/run_lexicon02_data_gate.py, and dedicated workflow .github/workflows/nca-3.0-lexicon02-data-gate.yml.
- Controlled synthetic fixture: 16 training observations and 12 held-out observations; training/held-out context-template families and opaque observation IDs are disjoint.
- Learner-facing payload allowlist contains only observation_id and raw text. Gold spans, hidden concept IDs, family IDs, and split labels remain evaluator-side and are not serialized.
- Hidden evaluator returns aggregate exact-span and pairwise concept-clustering metrics only. Canary, schema, split-integrity, deterministic-seed, invalid-ID, malformed-prediction, and oracle-mutation tests added.
- Important limitation: evaluator separation is an in-process Python API boundary, not a sandbox against hostile code. Independent-process isolation remains a required later gate.
- No segmentation learner or grounding learner is implemented. No autonomous language learning, semantic understanding, or transfer result is claimed. Exact-head CI pending.


## NCA-3.0-LEXICON-02 — DATA-GATE-RESULT-01

- Tested code commit: 8095f3acee53a3a7586f81f02ee871375021dfac.
- Dedicated Push workflow #47363392322 succeeded; 12/12 focused tests passed and deterministic runner completed.
- Fixture: 16 training / 12 held-out observations; 4 train context families / 3 held-out families; observation overlap 0; context-family overlap 0.
- Learner payload allowlist passed; canary hits 0; hidden fields exposed false.
- Training payload SHA-256: 3787c3d4328a05f07913ac23dfcca6c39b8c5fd7fd0e16242557111144fbe7b3. Held-out payload SHA-256: fa07c5d798f733cf1ec708cf268d28748fc39964d3949aa5e1a85bf9361af953.
- Empty-prediction smoke yielded segmentation F1=0 and grounding pairwise F1=0 by design; this validates evaluator behavior only, not learning.
- Initial test expectation failure is preserved in experiments/NCA-3.0-LEXICON-02/CI-FAILURE-01.md.
- Bounded conclusion: fixture/evaluator protocol gate PASS at the exact tested code commit; learning capability NOT TESTED. In-process Python separation is not a hostile-code security sandbox.


## NCA-3.0-LEXICON-02 — evaluator process isolation prototype

- Added nca/lexicon02_evaluator_worker.py and nca/lexicon02_process.py.
- Trusted harness passes evaluator gold records through a dedicated inherited pipe; frozen predictions enter worker stdin; only aggregate metrics return on stdout. Gold records are not placed in worker argv/env or learner payload.
- Added tests/test_lexicon02_process.py and changed the deterministic data-gate runner to call the evaluator worker process.
- Workflow now includes process-boundary tests.
- Security limitation: this is process/API separation, not an OS sandbox. Same-UID hostile code may still inspect or interfere with processes through OS facilities. No hostile-code isolation claim is made.
- No learner process has been implemented or integrated. Exact-head CI is pending; segmentation learner remains blocked.


## NCA-3.0-LEXICON-02 — PROCESS-GATE-RESULT-01

- Tested commit: 130f40ab2cc466d4951b94fb97963a37f40eacec.
- Dedicated workflow #47373066224 succeeded; 17/17 tests passed and deterministic data gate runner completed with all_passed=true.
- Evaluator runs in a separate Python worker process. Gold is delivered via a dedicated inherited pipe; frozen predictions arrive via stdin; only aggregate metrics return via stdout.
- Held-out count 12; train/held-out context-family overlap 0; both evaluator responses disclose zero gold labels.
- Initial process test failure is preserved in experiments/NCA-3.0-LEXICON-02/PROCESS-CI-FAILURE-01.md.
- Scope: trusted harness/worker protocol PASS only. This is not an OS sandbox against hostile same-UID code. No learner process or autonomous learning capability has been implemented/tested.


## NCA-3.0-LEXICON-02 — LEARNER-PROCESS-GATE-RESULT-01

- Tested commit: 5b556b86ab157e7cf6aba4a854a5d1e9aa8af587.
- Dedicated workflow #47373456286 succeeded; 21/21 tests passed; deterministic runner all_passed=true.
- Learner protocol probe runs as a separate process and receives only raw training observations plus unlabeled held-out observations. Public schema allowlist passed; extra inherited file descriptors: none.
- Probe emits empty predictions and explicitly reports learning_implemented=false. This validates the process input contract, not learning.
- Evaluator is started after learner probe exits; gold pipe is never passed to learner process. Both are separate processes, but same-UID OS-level hostile-code isolation is not provided.


## NCA-3.0-LEXICON-02 / SEGMENTATION-01 — design opened (2026-12-05)

- Design record: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-01-DESIGN.md`.
- Audit baseline HEAD: `9f699f8c9d2713e666b791bd0a6ba6117d837bed`; learner public-input protocol gate remains 21/21 tests at code commit `5b556b86ab157e7cf6aba4a854a5d1e9aa8af587`.
- Fixture v1 audit: four hidden surface forms, each exactly two characters; each appears four times in training and three times in held-out. This validates a narrow repeated-fragment projection setup, not open-vocabulary segmentation, variable-length boundary induction, or natural Chinese segmentation.
- Decision: preserve v1 unchanged as the protocol baseline. Design fixture v2 with variable-length units, high-frequency cross-boundary distractors, overlapping prefixes/suffixes, unseen units, group-isolated contexts, and held-out recombinations. Score exact spans, character boundaries, candidate ranking, coverage, and UNKNOWN behavior against frequency/fixed-length/longest-match baselines.
- Design document commit: `d1e7dcd20cda73638136dc338ccd9bbc96d86574`.
- No learner or fixture-v2 implementation yet. No learning-capability result claimed. PR #42 remains open, draft, and unmerged.
- Exact-commit Actions result for the design-only commit was not available at the time of this record; do not claim CI pass for this commit.


## SEGMENTATION-01 fixture v2 — implemented and gated (2026-12-05)

- New isolated implementation: `nca/segmentation01_fixture_v2.py`; v1 fixture remains unchanged.
- New evaluator process boundary: `nca/segmentation01_process_v2.py` and private worker `nca/segmentation01_evaluator_worker_v2.py`. Gold records travel through a dedicated inherited pipe to the evaluator worker; predictions travel over stdin; only aggregate metrics return. This is process separation, not an OS sandbox against hostile same-UID code.
- Dataset: 24 training observations, 10 held-out observations; known target-unit lengths cover 1–5 Unicode code points; held-out includes recombinations and 2 entirely unseen-expression cases. Training/held-out observation ID overlap = 0; context-family overlap = 0; public payload fields are allowlisted to opaque ID + raw text.
- Metrics: exact target-span precision/recall/F1; character-boundary precision/recall/F1; false-positive count on unseen-expression cases. Out-of-range spans are rejected.
- First fixture-only gate: commit `6b9b77af91c0eb4d7086058777cef605d4d702a7`, workflow run `47472002468`, 11/11 tests passed; empty baseline F1=0; all checks passed.
- Isolated-worker hardening gate: commit `d097eec4efa36d7711dec400d094a73fe1e5ccbb`, workflow run `47472209550`, 15/15 tests passed; evaluator worker aggregate-only checks passed; empty baseline F1=0; unseen-expression false positives=0 for empty predictions; `all_passed=true`.
- This is fixture/evaluator protocol validation only. No segmentation learner, baseline comparison, semantic grounding, or learning-capability result exists yet. Do not describe it as autonomous segmentation success.
- Current branch HEAD at archive time: `d097eec4efa36d7711dec400d094a73fe1e5ccbb`.


## SEGMENTATION-01 v2 heuristic baselines — measured (2026-12-05)

- Baselines added: empty, frequency-substring (min 4 total occurrences and 2 distinct observations), fixed 2-code-point windows, and greedy longest-match (min 3 occurrences and 2 distinct observations). Parameters are frozen in `experiments/run_segmentation01_baselines.py`; no held-out tuning.
- Test suite: 22/22 passed in workflow run `47472564614` on code/test commit `766b4aa208b49cfdd36154e2295a01422ccd5bc1`. Fixture data gate also reported `all_passed=true`.
- Held-out gold: 16 target spans, 24 boundaries, 10 cases (including 2 unseen-expression cases).
- Exact-span results:
  - Empty: F1 0.000, no predictions.
  - Frequency: precision 0.111, recall 1.000, F1 0.200; 144 predicted spans; 12 false-positive spans on unseen-expression cases.
  - Fixed length 2: precision 0.047, recall 0.375, F1 0.084; 127 predicted spans; 23 unseen-expression false positives.
  - Longest match: precision 0.400, recall 1.000, F1 0.571; 40 predicted spans; 6 unseen-expression false positives.
- Longest-match is currently the strongest simple baseline. It still emits 24 false-positive spans overall and 6 on the two unseen-expression cases. A future candidate learner must be compared against this baseline, not merely against empty/fixed-length baselines.
- These are controlled synthetic results only. No NCA learner has been implemented; no autonomous learning, natural Chinese segmentation, lexical meaning, or semantic understanding is established.
- Code/test commit: `766b4aa208b49cfdd36154e2295a01422ccd5bc1`; workflow run: `47472564614`; workflow passed.


## SEGMENTATION-01 candidate discovery 01 — first measured result (2026-12-05)

- Added `nca/segmentation01_candidate_discovery.py`: raw substring enumeration (1–5 code points), repeated-observation evidence, left/right context diversity and entropy ranking. It receives only public raw training/held-out observations; no target spans, hidden labels, dictionary, tokenizer, pretrained model, or online LLM.
- Candidate evidence is append-free/statistical in this first prototype; it is not a semantic model. Output candidates may overlap and are not final tokenization.
- Candidate set (13): `风`, `海`, `山`, `山海`, `海风`, `山海风`, `记录`, `远方星河岸`, `风铃`, `青石桥`, `云杉林间`, `观察`, `查`. The context fragments (`记录`, `观察`, `查`) and subfragments (`风`, `海`) expose false candidate discovery.
- Final gate: workflow run `47473064518`, commit `d4ed3b54bb11428e3d5d5d64b75b5e017e8f31f6`, 29/29 tests passed; fixture/evaluator gate `all_passed=true`.
- Candidate discovery metrics on the fixed 10-case held-out split (16 gold spans): exact-span precision 0.381, recall 1.000, F1 0.552; boundary precision 0.571, recall 1.000, F1 0.727; 42 predicted spans, 26 false positives; 2 false-positive spans on the 2 unseen-expression cases. It did not abstain on any held-out case (`unknown_case_count=0`).
- Strongest simple baseline remains longest-match: exact-span precision 0.400, recall 1.000, F1 0.571; boundary F1 0.571; 40 predicted spans, 24 false positives; 6 unseen-expression false positives.
- Interpretation: candidate discovery improved boundary F1 and reduced unseen-expression false positives versus longest-match, but did not beat it on exact-span F1 and still overproduced context fragments. This is a useful partial result, not a pass for segmentation learning. The learner must improve candidate rejection/ambiguity handling and be retested without held-out tuning.
- No semantic grounding or NCA core integration. Synthetic corpus only; no natural Chinese segmentation or understanding claim.


## SEGMENTATION-02 — three-way validation and abstention design frozen (2026-12-05)

- Preregistered design: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-02-DESIGN.md`.
- SEGMENTATION-01 v2 and candidate discovery 01 are frozen. Their held-out labels/metrics are diagnostic history only and MUST NOT tune the next method.
- Next fixture must use disjoint train / validation / final-heldout generation families and opaque IDs. Validation may guide candidate and threshold selection; final-heldout is sealed and evaluated once after source/parameters are frozen.
- The new protocol separately measures exact spans, character boundaries, unseen-expression false positives, known-case coverage, false abstention, and UNKNOWN precision/recall/F1. Segmentation and abstention must not be collapsed into one score.
- Required stress cases include cross-boundary distractors, context fragments, overlapping candidates, known units in new contexts, unseen expressions, and candidate substrings shared by known/unknown cases.
- Baselines include empty, frequency, fixed-length, longest-match, frozen SEGMENTATION-01 candidate discovery 01, and the new method. Tunable parameters are selected on validation only.
- This is a preregistration only. No SEGMENTATION-02 fixture, learner, or capability result is claimed yet.


## SEGMENTATION-02 three-way fixture and validation evaluator — data gate passed (2026-12-05)

- Added `nca/segmentation02_fixture.py`, `nca/segmentation02_evaluator_worker.py`, `nca/segmentation02_process.py`, `tests/test_segmentation02_fixture.py`, `experiments/run_segmentation02_data_gate.py`, and workflow `.github/workflows/nca-3.0-segmentation02-data-gate.yml`.
- Fixture seed: `20261206`. Public partitions: train 24, validation 10, final held-out 10. Generation/context-family counts are 24 / 10 / 10; observation ID overlap = 0; context-family overlap = 0. Target-unit lengths cover 1–5 Unicode code points.
- Public learner-facing rows contain only opaque observation ID and raw text. Evaluator-only gold records include target spans, family/split metadata, known-vs-unknown state, and a private canary. Canary is absent from all three public payloads.
- Validation includes 8 known and 2 UNKNOWN challenge cases. The validation empty baseline correctly returns exact-span F1 0, boundary F1 0, UNKNOWN recall 0; this is a protocol baseline, not a learner result.
- The evaluator runs in a separate process; gold is transferred only through an inherited private pipe and aggregate metrics return on stdout. This is process separation, not an OS sandbox.
- The current harness now explicitly refuses to score `final_heldout`; final partition status remains `SEALED_NOT_EVALUATED`. A misleading constant `canary_hits=0` metric was removed rather than presenting a hard-coded zero as a probe result. False abstentions are separately reported.
- First data-gate run `47475883392` passed; its result was superseded by hardening that seals final held-out. Final hardened run: `47475969550`, job `145535376437`, exact tested commit `68dad7171905d857137d61b46565b2e9098ca58f`; 13/13 tests passed and the validation-only runner reported `all_passed=true`.
- Implementation commits: fixture `c43383c`; worker `bba02cf`; process harness `329ce39`; tests `d0b4c66`; runner `b66f7b1`; workflow `683aaa7`; hardening commits `127499d`, `ae83da0`, `68dad71`.
- Scope: synthetic fixture, split integrity, public payload allowlist, aggregate evaluator protocol, and final-heldout lock only. No segmentation candidate learner, no natural-language learning, no semantic grounding, and no cognitive-core integration have been implemented or validated.

### Next
Implement candidate discovery 02 against train and validation only. Record all parameter trials and failed hypotheses. Do not invoke the final-heldout evaluator until the learner and parameters are frozen in a new exact commit.


## SEGMENTATION-02 validation baselines 01 — historical methods measured (2026-12-05)

- Added frozen baseline module `nca/segmentation02_baselines.py`, tests, and `experiments/run_segmentation02_validation_baselines.py`. This runner scores Validation only; final-heldout remains sealed.
- Exact validation workflow: `47476191228`, job `145536120170`, exact tested commit `870ace49c107caedd824adfca4b68cdf8018a39c`; 18/18 tests passed, three-way data gate `all_passed=true`, baseline runner completed.
- Validation contains 16 gold spans and 24 gold boundaries across 8 known cases; 2 UNKNOWN cases.
- Frozen baseline results:
  - Empty: exact-span F1 0.000; boundary F1 0.000; UNKNOWN F1 0.000.
  - Frequency (min 4 occurrences, 2 observations): exact-span F1 0.209; boundary F1 0.369; 137 predicted spans; 11 false-positive spans on UNKNOWN cases.
  - Fixed length 2: exact-span F1 0.087; boundary F1 0.289; 122 predicted spans; 22 UNKNOWN false-positive spans.
  - Longest match (min 3 occurrences, 2 observations): exact-span F1 0.561; boundary F1 0.516; 41 predicted spans; 5 UNKNOWN false-positive spans.
  - Frozen SEGMENTATION-01 candidate discovery 01 parameters: exact-span F1 0.561; boundary F1 0.738; 41 predicted spans; 3 UNKNOWN false-positive spans.
- Candidate discovery 01 tied longest-match on exact-span F1 and improved boundary F1 / UNKNOWN false-positive spans on this validation split, but it still did not abstain on either UNKNOWN case (UNKNOWN F1 0). It also selected context fragments such as `复核`, `记`, and `材料`. These are validation diagnostics only; they do not prove semantic learning.
- No parameter tuning against final-heldout. Final partition status remains `SEALED_NOT_EVALUATED`.

### Next research task
Candidate discovery 02 must separately test (a) rejecting overlapping subfragments/context fragments and (b) per-observation UNKNOWN abstention. Do not combine them into one success score. Parameter selection is allowed on Validation only; final-heldout remains locked.


## SEGMENTATION-02 Candidate Discovery 01 — negative validation result (2026-12-05)

- Permanent report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-02-CANDIDATE-DISCOVERY-01.md`.
- Added overlap-aware weighted interval projection and a separate abstention threshold sweep. Candidate induction reused frozen SEGMENTATION-01 candidate discovery 01 parameters; only Validation was scored.
- Exact CI: run `47476495820`, job `145537072971`, tested commit `0fef3a96813ba328b9130164a37829cf9b09506c`; 25/25 tests passed and the validation-only runner completed. Final-heldout remained sealed.
- Weighted non-overlap projection: 13 candidates, 28 predicted spans, exact F1 0.364 (8 TP / 20 FP; precision 0.286, recall 0.500), boundary F1 0.719 (23/24 boundaries recalled), 2 false-positive spans on UNKNOWN cases. It underperformed frozen candidate discovery 01 on exact F1 (0.561) and boundary F1 (0.738), despite fewer predictions.
- Abstention threshold 1: identified both UNKNOWN cases (recall 1.0, F1 0.571) but falsely rejected 3 of 8 known cases (known coverage 5/8; UNKNOWN precision 0.4). Threshold 2 falsely rejected 7 known cases; thresholds 3 and 4 rejected all 8 known cases. The count heuristic is not useful.
- Negative conclusion: non-overlap suppression loses legitimate nested/overlapping units; raw candidate count is not calibrated uncertainty. Preserve this result and do not integrate the selector into NCA core.
- Next: retain overlapping candidate evidence, test boundary support without forced single segmentation, and study UNKNOWN as a separate evidence-based decision. No final-heldout evaluation, semantic learning, lexical grounding, or natural-language understanding claim.


## Candidate evidence diagnostics and SEGMENTATION-03 design (2026-12-05)

- Permanent diagnostic: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-02-CANDIDATE-DIAGNOSTICS-01.md`. The diagnostic inspected only public train/validation text and candidate statistics; it did not access hidden gold labels.
- Diagnostic workflow: run `47476682234`, job `145537688690`, commit `90b25a38f26229292091dd0489484054f51965ff`; all workflow steps completed successfully.
- Candidate score ordering exposed a key defect: single-character fragments 风/海/山 scored 103.27 / 96.93 / 91.39, above longer expressions such as 山海风 (49.46), 远方星河岸 (37.35), 青石桥 (31.27), and 云杉林间 (31.19). Context fragments 复核/记/材料 also passed candidate filters. The score measures repetition and context diversity, not lexical confidence.
- New frozen design: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-DESIGN.md`. It separates candidate inventory discovery, occurrence segmentation, ambiguity retention/resolution, and UNKNOWN decisions. Candidate hypotheses and overlap relations must be preserved rather than greedily collapsed.
- The next learner should emit evidence-backed candidate hypotheses and competing interpretations. Explicit contextual feedback is a scoped evidence event, not an infallible global dictionary entry. Keep event history and conflicting evidence.
- No candidate inventory learner or semantic learning capability has yet been implemented. Final-heldout remains sealed.


## SEGMENTATION-03 candidate inventory gate 01 — validation result (2026-12-05)

- Permanent result: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-CANDIDATE-INVENTORY-GATE-01.md`.
- Added a three-way fixture with 26 train / 12 validation / 12 final-heldout observations. It includes an explicit ambiguity: the surface 山海风 is a target expression in one occurrence and a cross-boundary substring in another (山海 + 风铃).
- Initial failure is permanently preserved: run `47477295964`, 30/31 tests passed; fixture audit used the wrong family suffix. See `SEGMENTATION-03-FIXTURE-CI-FAILURE-01.md`.
- Corrected exact-head run `47477349830`, job `145539859086`, commit `b7dbbf84cb1fbeb02f8e8f92df8604ca92c22bec`; 31/31 tests passed, all workflow steps succeeded.
- Frozen candidate discovery 01 on validation inventory: 8 gold expression types; 14 proposed candidate surfaces; 8 TP, 6 FP, 0 FN; candidate type precision 0.571, recall 1.000, F1 0.727. Empty inventory baseline F1 0.
- This measures candidate type coverage only. It does not establish occurrence segmentation: 山海风 is a valid candidate type in one occurrence but crosses the target boundary in another. Final-heldout remains SEALED_NOT_EVALUATED.
- Decision: preserve overlapping candidate hypotheses and evidence. Do not force a unique segmentation or integrate into NCA core. Continue to candidate inventory precision, occurrence grounding, ambiguity resolution, and scoped feedback as separate questions.


## SEGMENTATION-03 occurrence-scoped feedback ledger — protocol gate passed (2026-12-05)

- Added `nca/segmentation03_feedback.py`: append-only feedback events are scoped to one observation ID and exact character span. Judgments are UNIT_HERE, NOT_UNIT_HERE, or UNSURE. Repeated surface forms in different contexts are not globally merged.
- Same surface can be SUPPORTED_HERE in one occurrence and REJECTED_HERE in another; aggregate surface status becomes CONTEXT_DEPENDENT. Opposing feedback on the same occurrence becomes CONFLICT while retaining both event IDs. UNSURE remains UNKNOWN. Event sequence, source, reason, and full snapshot history are retained.
- Added tests for occurrence scoping, context-dependent surface status, conflict retention, UNKNOWN, duplicate IDs, invalid spans, contiguous event sequence, and snapshot/restore.
- Final exact workflow: run `47477569989`, job `145540573494`, tested commit `38dd5e93b227689124f75394ce30726a8473aa0f`; 41/41 tests passed, and all fixture/baseline/diagnostic/inventory steps succeeded.
- This is a feedback evidence protocol, not an autonomous learner. No feedback is generalized into a global dictionary, and no semantic learning or cognitive-core integration is claimed.
- Earlier SEGMENTATION-03 fixture audit failure remains preserved at `SEGMENTATION-03-FIXTURE-CI-FAILURE-01.md`; corrected suffix-only commit is the passing run above.

### Next
Connect candidate inventory hypotheses to this occurrence-scoped evidence ledger without collapsing candidate overlaps. Test that feedback updates only the referenced occurrence, conflicting feedback remains visible, and the same surface can remain context-dependent. Do not evaluate final-heldout until this interaction protocol and learner are frozen.


## SEGMENTATION-03 candidate hypothesis store integration (2026-12-05)

- Added `nca/segmentation03_hypotheses.py`: candidate occurrences are retained as hypotheses with raw surface, observation/span, and discovery evidence IDs. Overlapping/nested candidates are not collapsed.
- Feedback can target only a registered candidate occurrence. Feedback at one occurrence does not modify another occurrence of the same surface. Rejection does not delete the candidate or its discovery evidence.
- Candidate-level aggregation distinguishes CONTEXT_DEPENDENT, CONFLICTING_OCCURRENCE_EVIDENCE, HAS_SUPPORTED_OCCURRENCE, HAS_REJECTED_OCCURRENCE, UNRESOLVED, and UNREVIEWED.
- Snapshot/restore preserves candidate occurrences and append-only feedback history; tampered feedback targeting an unregistered span is rejected.
- Permanent result: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-HYPOTHESIS-STORE-GATE-01.md`.
- Exact workflow: run `47478138246`, job `145542376203`, tested commit `6b0114247a3a66f7fd6b602d0467204843ce0aed`; 49/49 tests passed. Existing fixture, baselines, diagnostics, and inventory gate also passed.
- This is protocol integration only, not an autonomous learner. No natural-language segmentation, lexical meaning, semantic transfer, or cognitive-core integration claim. Final-heldout remains `SEALED_NOT_EVALUATED`.

### Next

Define a learner-facing proposal contract: input is public raw training observations; output is a set of candidate IDs and exact occurrence spans with provenance/evidence references. The contract must preserve overlapping candidates and permit no proposal / UNKNOWN. Test proposal validation and replay on train/validation only. Do not open final-heldout until this proposal contract and feedback protocol are frozen.


## SEGMENTATION-03 Proposal Contract v1 (2026-12-05)

- Added `nca/segmentation03_proposal.py` and `tests/test_segmentation03_proposal.py`.
- Public observations are bound by a canonical SHA-256 digest; proposals cannot silently be reused against changed input.
- Candidate proposals carry candidate ID/surface, exact occurrence spans, and references to bounded evidence records pointing into public source text. Overlapping/nested hypotheses are allowed; empty proposals are valid abstentions.
- Strict validation rejects unknown fields, digest mismatch, unknown observation IDs, invalid source spans, surface/source mismatch, duplicate candidate/evidence/occurrence IDs, unsupported evidence kinds, and missing evidence references.
- Validated proposals can be ingested into `CandidateHypothesisStore`; this preserves overlap and occurrence-scoped feedback.
- Permanent report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-PROPOSAL-CONTRACT-GATE-01.md`.
- Exact workflow: run `47483316912`, job `145559076001`, tested commit `e9a57f8c5412ff247384dc88155b0a66d17e507a`; 60/60 tests passed. Existing fixture, frozen validation baselines, candidate diagnostics, and candidate inventory gate passed.
- This is a protocol validator, not a learner. A valid proposal can still be linguistically wrong. No autonomous candidate discovery, segmentation learning, lexical grounding, or semantic transfer is demonstrated. Final-heldout remains `SEALED_NOT_EVALUATED`.

### Next

Build the SEGMENTATION-03 learner process adapter: send only public training observations; receive one JSON proposal; validate it against the exact input digest; then ingest it into the hypothesis store. First use a no-learning probe to test the boundary and confirm an empty proposal is handled as abstention. Do not call the probe a learner. Actual candidate generation follows as a separate implementation and must be compared with frozen validation baselines before final-heldout is opened.


## 2026-12-05 — SEGMENTATION-03 learner process boundary

Implemented `nca/segmentation03_learner_process.py`, a subprocess runner that passes only public observation IDs/raw text and an input digest, then validates the returned proposal. Added an empty-proposal protocol probe and process tests. This is not an OS sandbox and does not implement learning. The workflow test registration is updated, but the corresponding GitHub Actions result has not yet been verified; do not mark this gate PASS. See `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-LEARNER-PROCESS-GATE-01.md`.


## 2026-12-05 — First SEGMENTATION-03 raw-text proposer

Added `nca/segmentation03_candidate_proposer.py` and its subprocess worker. It enumerates recurrent raw substrings (default 1–5 code points), ranks by occurrence/context diversity, retains overlapping hypotheses, and emits occurrence evidence bound to the exact public input digest. Added proposer unit tests, process-contract integration coverage, and a train-input/validation-inventory experiment runner. This is a statistical substring proposer, not semantic understanding or autonomous cognitive learning. Workflow registration is updated, but the matching GitHub Actions run is unverified; do not claim PASS. Final-heldout remains `SEALED_NOT_EVALUATED`. See `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-RAW-PROPOSER-GATE-01.md`.


## SEGMENTATION-03 first raw-text proposer — validation CI passed (2026-12-05)

- First run [47489650352](https://github.com/xinghunbuxiu/nca/actions/runs/47489650352), job 145579220201, commit `ab16db5dfa3ace0266b44736ff0d224e3190f420`: 71/72 tests passed. The failed integration fixture provided only one left context, so the expected `山海风` candidate did not meet the declared diversity threshold. Permanent failure record: `SEGMENTATION-03-RAW-PROPOSER-CI-FAILURE-01.md`.
- Corrected test fixture only (three distinct left contexts), no algorithm change. Corrected run [47489653765](https://github.com/xinghunbuxiu/nca/actions/runs/47489653765), job 145579230733, commit `02741f7569c7bd8e1ebcaaadd2187d89b429ca8f`: 72/72 tests passed; proposer validation runner completed.
- Results: 14 candidate types; 165 occurrence/evidence records; validation inventory 8 TP / 6 FP / 0 FN; P=0.571, R=1.000, F1=0.727. This ties the frozen candidate-discovery-01 baseline and does not improve it.
- The result validates the proposer process path and proposal schema only. It does not establish occurrence segmentation or semantic learning. Final-heldout remains sealed.
- Next: occurrence-level feedback and evidence revision, preserving same-surface context dependence, overlapping hypotheses, conflicts, and append-only history.


## SEGMENTATION-03 revision journal — CI passed (2026-12-05)

- Added `nca/segmentation03_revision.py`: append-only, hash-chained occurrence feedback revisions with before/after status, source feedback, prior revision digest, hypothesis-store digest, and replay verification.
- Added seven tests and a controlled revision-cycle runner using raw synthetic observations and explicit feedback.
- Exact workflow [47493302109](https://github.com/xinghunbuxiu/nca/actions/runs/47493302109), job 145590686825, tested commit `1984e6d42d2df9fb79c211ebcea57fb7e22c2253`: 79/79 tests passed; all gate steps completed.
- Same surface can be supported in one context and rejected in another (CONTEXT_DEPENDENT); contradictory feedback on the same occurrence becomes CONFLICT. Snapshot replay is identical. All events remain recorded.
- This is a feedback evidence/replay protocol, not autonomous learning. No gold labels or final-heldout used; no semantic or segmentation claim.
- Next: a distinct occurrence decision layer that preserves multiple hypotheses and returns supported/conflict/UNKNOWN without globalizing one occurrence's feedback.


## SEGMENTATION-03 occurrence decision protocol — CI passed (2026-12-05)

Added `OccurrenceDecisionEngine` and tests for overlapping hypotheses, UNKNOWN, supported-with-unresolved-alternatives, local support, multiple supported candidates, conflict, and same-surface cross-context isolation. Workflow [47493687713](https://github.com/xinghunbuxiu/nca/actions/runs/47493687713), job 145591879042, tested commit `c4dea12598a39d85343ba41d2d1c45b370bd7285`, succeeded. The controlled runner confirmed that unresolved alternatives prevent a forced winner, conflicting feedback remains visible, and feedback in one observation does not affect the same surface in another. This is evidence-scoped decision logic, not autonomous learning. Final-heldout remains sealed.


## SEGMENTATION-03 inquiry/teacher-response protocol — implementation pending CI

- Added `nca/segmentation03_interaction.py` with append-only inquiry records and teacher responses.
- Inquiry commitment is required before response acceptance. Evidence IDs are validated against the exact candidate occurrence. Teacher responses inherit the inquiry's exact observation/span and are converted into the existing feedback event, then appended through the hash-chained revision journal.
- Response and inquiry IDs are unique; sequences and SHA-256 digests are retained. Snapshot restore checks the interaction records against the revision journal.
- Added `tests/test_segmentation03_interaction.py` and `experiments/run_segmentation03_interaction.py`. Workflow registration is in place; CI must be inspected before claiming a pass.
- The controlled experiment uses synthetic teacher feedback only. This is not an adaptive question generator, autonomous semantic learning, or lexical grounding. Final-heldout remains SEALED_NOT_EVALUATED.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INTERACTION-GATE-01.md`.

- Exact workflow [47494281646](https://github.com/xinghunbuxiu/nca/actions/runs/47494281646), job `145593771618`, tested commit `bd25a626abb192cfa389cae157c5a3236afcbe26`: 97/97 tests passed; inquiry runner completed with exact-occurrence update, cross-context isolation, digest binding, and identical checkpoint replay. Final-heldout was not accessed.


## SEGMENTATION-03 maximum-overlap inquiry policy — CI pending

- Added `nca/segmentation03_inquiry_policy.py`, tests, and a controlled runner.
- Policy deterministically selects the unresolved occurrence with the largest count of overlapping candidate hypotheses, requires local evidence, and abstains when no useful inquiry can be grounded. Tie-breaking is stable and independent of insertion order.
- It emits a question proposal only; it does not generate teacher answers or inspect hidden labels. CI run must be checked before claiming a pass.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-POLICY-BASELINE-01.md`.

## SEGMENTATION-03 inquiry effect comparison — verified

- Workflow [47502983469](https://github.com/xinghunbuxiu/nca/actions/runs/47502983469), job `145620943932`, triggered by commit `4c1264980e782bf4271b44d5f3fbb4c53b25bae0`: SUCCESS, 109/109 tests.
- Controlled fixture: no-inquiry burden 3→3; one inquiry plus synthetic `UNIT_HERE` answer 3→2 (one occurrence decisive, 33.33% reduction); `UNSURE` 3→3; contradictory feedback 3→3 with CONFLICT preserved.
- Even after one answer, the full region remained `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES`; two overlapping alternatives remained unresolved. The result is evidence-ledger throughput, not semantic learning or proof that the question was useful in natural language.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-EFFECT-01.md`. Final-heldout remains sealed.

## SEGMENTATION-03 multi-turn inquiry — verified

- Workflow [47503170989](https://github.com/xinghunbuxiu/nca/actions/runs/47503170989), job `145621527255`, PR head `8de65929b512aaf8a0edcbf696cab16015916d6b`: SUCCESS, 112/112 tests.
- Three-candidate controlled fixture: selector asked `candidate-shf`, `candidate-sh`, `candidate-fl` in order. After synthetic answers, local decision advanced from `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES` to `SUPPORTED_LOCAL`; burden 3→0 after three answers. No-inquiry baseline remained 3→3. Once all candidates were decisive, policy abstained.
- This proves the deterministic evidence-update loop operates on the synthetic fixture only. Teacher answer mapping is in the same runner process (not a security boundary); no autonomous semantic learning, natural question quality, or cross-context transfer is established. Final-heldout remains sealed.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-MULTI-TURN-INQUIRY-GATE-01.md`.

## Inquiry repeat guard — initial interim status (superseded by verified result below)

- Negative test run [47503390197](https://github.com/xinghunbuxiu/nca/actions/runs/47503390197) failed with three `TypeError` errors because the selector did not accept inquiry history. The failure is preserved in `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-REPEAT-GUARD-CI-FAILURE-01.md`.
- At this historical point the correction had been implemented but its CI had not yet been inspected. The subsequent verified result is recorded in the section below; this interim note is retained to preserve chronology.


## SEGMENTATION-03 inquiry repeat guard — verified (2026-12-05)

- Corrected PR workflow [47503551878](https://github.com/xinghunbuxiu/nca/actions/runs/47503551878), job `145622691436`, and Push workflow [47503548242](https://github.com/xinghunbuxiu/nca/actions/runs/47503548242) both succeeded. Focused suite: 115 tests, all passed.
- Repeat guard passes for prior UNSURE, pending duplicate, and all-unresolved-already-asked abstention. The original failed run [47503390197](https://github.com/xinghunbuxiu/nca/actions/runs/47503390197) remains archived.
- This is deterministic inquiry-history correctness only; no question quality or semantic learning is established. Final-heldout remains sealed.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-REPEAT-GUARD-GATE-01.md`.

## Initial contrastive inquiry design status (superseded by protocol gate below)

- Frozen design: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-DISCRIMINATING-INQUIRY-DESIGN-01.md`.
- Compare S0 no inquiry, S1 candidate-local binary inquiry, and S2 contrastive inquiry over explicit registered segmentation alternatives. Every alternative must be grounded in local evidence; incomplete alternatives require abstention. Measure discrimination, interaction cost, uncertainty reduction, unnecessary inquiry, abstention, cross-context contamination, and false certainty after UNSURE/conflict.
- At design-freeze time this was design only. The protocol implementation and its validation gate are now recorded in the later contrastive inquiry section below. The strategy comparison itself remains untested; final-heldout remains sealed.


## SEGMENTATION-03 contrastive inquiry protocol — verified (2026-12-05)

- Added `nca/segmentation03_contrastive_inquiry.py`, `tests/test_segmentation03_contrastive_inquiry.py`, and `experiments/run_segmentation03_contrastive_inquiry.py`. The protocol commits alternatives before response; every alternative must be an exact contiguous tiling of the queried region using registered candidate occurrences and occurrence-local evidence. Every registered overlapping candidate must be represented by at least one alternative. Unsupported, incomplete, invented, or stale spans are rejected.
- Response options are a listed segmentation alternative, `NONE_OF_THE_ABOVE`, or `UNSURE`. The selected alternative marks its exact occurrences supported and competing registered occurrences rejected; NONE rejects the current local inventory; UNSURE preserves UNKNOWN. Contradictory responses preserve CONFLICT. Hash-chained revisions, inquiry digest binding, and checkpoint replay are verified. No cross-context promotion.
- Push [47505695137](https://github.com/xinghunbuxiu/nca/actions/runs/47505695137) / job `145629339847` and PR [47505698723](https://github.com/xinghunbuxiu/nca/actions/runs/47505698723) / job `145629351696`: both SUCCESS, 126/126 tests, all 17 workflow steps completed. The earlier failed test run [47505525296](https://github.com/xinghunbuxiu/nca/actions/runs/47505525296) remains preserved; it was a test expectation mismatch and was corrected.
- Controlled synthetic runner result: 2 registered alternatives / 3 grounded spans; UNKNOWN → SUPPORTED_LOCAL after one synthetic teacher choice; one supported and two rejected occurrences; inquiry digest binding and checkpoint replay passed. This is protocol validation only. S2 has not been shown superior to S1 because the answer contains more information than a binary response. No natural question quality or autonomous language learning claim. Final-heldout remains sealed.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-CONTRASTIVE-INQUIRY-GATE-01.md`.

## Next

Create a validation-only complete/incomplete candidate-inventory fixture and compare S0/S1/S2 with information-aware scoring. Incomplete candidate sets must cause abstention. Keep final-heldout sealed.


## SEGMENTATION-03 information-aware inquiry metrics — CI pending

- Added `nca/segmentation03_inquiry_metrics.py`, `tests/test_segmentation03_inquiry_metrics.py`, and `experiments/run_segmentation03_inquiry_metrics_sanity.py`.
- The metric layer separately reports prior/posterior entropy and uncertainty reduction in bits, answer-option capacity, accuracy, coverage, selective accuracy, abstention, false certainty, and inquiry count. This prevents treating a multi-option S2 answer as information-equivalent to a binary S1 answer.
- Synthetic sanity case: two-option answer capacity = 1 bit; four-option capacity = 2 bits; both produce the same synthetic posterior uncertainty reduction = 1 bit and accuracy = 1.0. This validates metric bookkeeping only, not actual S0/S1/S2 performance or natural teacher information.
- Push workflow [47508461011](https://github.com/xinghunbuxiu/nca/actions/runs/47508461011) on commit `97d2e02e436b94afdef4d4e4be28b8c642f720b6` was queued at the time of this record. Do not mark PASS until exact run completion is verified.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-METRICS-GATE-01.md`. Final-heldout remains sealed.


## SEGMENTATION-03 information-aware inquiry metrics — verified

- Push [47508461011](https://github.com/xinghunbuxiu/nca/actions/runs/47508461011), job `145638018961`: SUCCESS, **131/131 tests passed**. PR [47508464005](https://github.com/xinghunbuxiu/nca/actions/runs/47508464005), job `145638028168`: SUCCESS. All 18 experiment steps completed.
- All five new metric tests passed. Synthetic check: two-option answer capacity 1 bit, four-option capacity 2 bits, while both synthetic posterior updates reduce uncertainty by 1 bit. Answer capacity and measured posterior information gain remain distinct.
- This is a metric implementation gate only, not a real strategy comparison or learning result. Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-METRICS-GATE-01.md`.
- Next: validation-only fixture must distinguish complete inventories, registered-but-untilable inventories, ambiguity, and same-surface context dependence; compare S0/S1/S2 without exposing evaluator labels. Final-heldout remains sealed.


## SEGMENTATION-04 validation fixture — corrected fixture CI pending

- Five synthetic validation cases cover multiple valid segmentations, context-dependent same-surface boundaries, unique segmentation, and incomplete inventory. Public learner payload contains only opaque IDs, raw text, candidate spans/surfaces, and local evidence IDs.
- Initial fixture CI [47511777989](https://github.com/xinghunbuxiu/nca/actions/runs/47511777989): 137/137 passed. Process-isolated evaluator CI [47511894219](https://github.com/xinghunbuxiu/nca/actions/runs/47511894219): 138/138 passed; private gold arrives over a dedicated inherited pipe, predictions over stdin, and only aggregate metrics are returned. Not an OS sandbox.
- A later design review found the first incomplete-inventory case accidentally contained a full-span candidate. The original test result is retained, and the correction is documented in `SEGMENTATION-04-FIXTURE-REVIEW-CORRECTION-01.md`. Removed that candidate and added an explicit uncovered-character assertion.
- Corrected rerun [47511965900](https://github.com/xinghunbuxiu/nca/actions/runs/47511965900), job `145649078829`: SUCCESS, **138/138 tests**, all 19 steps passed. The corrected gap is explicitly asserted; aggregate evaluator correctly scores the incomplete-inventory abstention.
- All-abstain baseline: 1/5 correct; incomplete inventory correctly abstained 1/1, but complete-case coverage 0.0. This demonstrates caution, not problem-solving. S0/S1/S2 comparison is not yet run. Final-heldout remains sealed.


## SEGMENTATION-04 S0/S1/S2 comparison protocol — design frozen (2026-12-05)

- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-04-S0-S1-S2-COMPARISON-DESIGN-01.md` (commit `b26b67466cd6b71467ed3582b4c3135ed110705b`).
- Frozen definitions: S0 abstains without inquiry; S1 asks occurrence-local binary questions; S2 asks an evidence-grounded contrastive segmentation question. First implementation will use a deterministic synthetic response oracle isolated from strategy processes; this is protocol simulation, not natural teacher behavior.
- Fairness rules separate inquiry count, answer-option capacity, and realized posterior uncertainty reduction. The evaluator must not manufacture a strategy posterior. Multi-valid segmentation remains ambiguous; incomplete inventory must cause abstention; UNSURE/CONFLICT and context locality are mandatory.
- This five-case fixture is a protocol gate only, not a basis for selecting a winning strategy. Final-heldout remains sealed. Implementation and CI are pending.


## SEGMENTATION-04 S0/S1/S2 strategy decision layer — CI pending

- Added `nca/segmentation04_strategies.py` and `tests/test_segmentation04_strategies.py`. S0 abstains; S1 consumes exact-occurrence YES/NO/UNSURE and only commits a unique fully-supported tiling; S2 enumerates registered-evidence complete tilings and accepts only a listed alternative. A missing complete tiling forces abstention.
- Tests cover gap detection, unique-vs-ambiguous outcomes, UNSURE preservation, S2 listed-option validation, incomplete-inventory abstention, same-surface context isolation, and surface/span validation.
- Strategy code consumes public payload and externally supplied responses only; it does not access hidden evaluator records or synthesize teacher answers. This is a decision-layer gate, not a performance comparison.
- Workflow path and test list updated. PR run `47513007634` was queued at last inspection; CI conclusion pending. Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-04-S0-S1-S2-STRATEGY-GATE-01.md`. Final-heldout remains sealed.


## SEGMENTATION-04 S0/S1/S2 strategy decision layer — verified (2026-12-05)

- Added public-input-only `nca/segmentation04_strategies.py` and `tests/test_segmentation04_strategies.py`. S0 abstains; S1 consumes exact-occurrence YES/NO/UNSURE and commits only a unique fully-YES grounded tiling; S2 enumerates only complete tilings from registered candidate occurrences and accepts only an explicitly listed alternative. No complete tiling means abstention.
- Nine new tests cover S0, gap detection, S1 unique/ambiguous/UNSURE handling, S2 listed-option validation and incomplete-inventory abstention, context locality, and surface/span integrity.
- PR workflow [47513007634](https://github.com/xinghunbuxiu/nca/actions/runs/47513007634), job `145652324022`: SUCCESS, **147/147 tests passed**. All workflow steps completed.
- This is a decision-layer correctness gate using externally injected response fixtures. No isolated synthetic oracle or fair strategy-performance comparison has run; no winner is declared. Final-heldout remains sealed. Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-04-S0-S1-S2-STRATEGY-GATE-01.md`.


## SEGMENTATION-04 S0/S1/S2 isolated-oracle comparison — corrected validation gate passed (2026-12-05)

- Added process-isolated synthetic response oracle: nca/segmentation04_oracle_worker.py, nca/segmentation04_oracle_process.py; coordinator experiments/run_segmentation04_s0_s1_s2.py; tests tests/test_segmentation04_oracle.py.
- Strategies receive only public observations and response messages. Oracle receives inquiries plus private fixture labels over a dedicated pipe. Evaluator receives predictions and private labels separately and returns aggregate metrics only. Process isolation is not an OS sandbox.
- First run defect preserved in experiments/NCA-3.0-LEXICON-02/SEGMENTATION-04-SYNTHETIC-ORACLE-FAILURE-01.md: list/tuple span mismatch caused S1 false NO answers. Corrected span normalization and added regression assertions for YES/NO.
- Exact corrected HEAD 8a7f1bba6fc0d3014a35f4b978bf2981b75f6a6d: Push [47514952713](https://github.com/xinghunbuxiu/nca/actions/runs/47514952713), job 145658305459, and PR [47514956619](https://github.com/xinghunbuxiu/nca/actions/runs/47514956619), job 145658317328: both SUCCESS, **151/151 tests passed**.
- Same five validation cases: S0 1/5 correct (20%, coverage 0/4); S1 4/5 (80%, complete-case coverage 3/4), S2 4/5 (80%, coverage 3/4). S1: 15 inquiries, 23.774 response-capacity bits. S2: 4 inquiries, 7.585 response-capacity bits. Both inquiry strategies: zero false certainty; one ambiguous complete case remains UNKNOWN; incomplete inventory correctly abstained.
- Do not declare a winner: five cases, deterministic idealized oracle, and no realized posterior information gain. No natural teacher or autonomous learner evaluated. Final-heldout remains sealed.
- Full report: experiments/NCA-3.0-LEXICON-02/SEGMENTATION-04-S0-S1-S2-SYNTHETIC-ORACLE-GATE-01.md.


## SEGMENTATION-05 source-noise and disagreement stress — passed (2026-12-05)

- Added nca/segmentation05_source_consensus.py, a source-aware exact-occurrence audit. Repeated events from one source do not count as independent corroboration; multi-source agreement is not promoted to truth; cross-source support/rejection is CONFLICT; UNSURE remains UNKNOWN; context remains local.
- Added seven tests and runner experiments/run_segmentation05_source_noise_stress.py covering single-source answer, same-source repetition, independent agreement, contradiction, UNSURE, context locality, and invalid input.
- Exact code/test HEAD b91e9473d96c0ae5598daf9dfffb9098f5acc921: Push [47522394878](https://github.com/xinghunbuxiu/nca/actions/runs/47522394878), job 145681416751, and PR [47522398893](https://github.com/xinghunbuxiu/nca/actions/runs/47522398893), job 145681429946: both SUCCESS, **158/158 tests passed**; stress runner completed.
- Important limitation: one confidently wrong source cannot be detected without independent calibration evidence. Source IDs do not prove statistical independence; agreement is not truth. No source reliability learning, Bayesian posterior, majority vote, or autonomous learning claim.
- Report: experiments/NCA-3.0-LEXICON-02/SEGMENTATION-05-SOURCE-NOISE-STRESS-GATE-01.md.
- Next: design a calibration/target separation experiment for source reliability, with calibration labels isolated from target inference and correlated-source assumptions made explicit. Final-heldout remains sealed.


## SEGMENTATION-06 source reliability calibration — verified (2026-12-05)

- Added `nca/segmentation06_source_calibration.py`, eight tests, and `experiments/run_segmentation06_source_calibration.py`.
- Calibration-only Beta-Binomial estimator uses an explicit positive Beta prior and adjudicated per-source outcomes. Zero-sample sources retain the prior and are marked UNCALIBRATED.
- Reports posterior alpha/beta, mean, variance, and a clipped normal-approximation 95% band (not an exact credible interval).
- Shared correlation groups are explicitly marked; likelihood multiplication across members is warned against. Unique group IDs are not proof of independence.
- Rejects duplicate calibration IDs, unknown sources, invalid priors, and non-CalibrationRecord inputs. Target evidence is not accepted by this estimator API.
- Exact code/test HEAD `f371ed2edf15fc19925698d5ccc11cdc233e609d`: Push [47525359636](https://github.com/xinghunbuxiu/nca/actions/runs/47525359636), job 145690620458, SUCCESS; PR [47525363687](https://github.com/xinghunbuxiu/nca/actions/runs/47525363687), job 145690632060, SUCCESS, **166/166 tests passed**. All 22 workflow steps completed.
- This is not yet a secure calibration/target process boundary, target posterior aggregator, source drift model, or linguistic decision policy. Python type checks are not a security boundary. No final-heldout data was accessed.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-06-SOURCE-RELIABILITY-CALIBRATION-GATE-01.md`.


## SEGMENTATION-07 calibration / target process isolation — verified (2026-12-05)

- Added calibration worker, target worker, trusted orchestration harness, nine tests, and a deterministic synthetic runner.
- Adjudicated calibration records are sent only to the calibration subprocess. The target subprocess receives only unlabelled target observations plus a reduced, label-free source reliability summary.
- Strict target payload allowlists reject hidden labels and metadata. Calibration/target IDs and context-family IDs must be disjoint.
- Target disagreement remains CONFLICT; UNSURE remains UNKNOWN. No majority vote, target posterior, or target-driven source-reliability update is implemented.
- Exact code/test HEAD `ab60bac2e1b22c318d2c213d953607db1e13cc75`: Push [47535411566](https://github.com/xinghunbuxiu/nca/actions/runs/47535411566), job 145721600010, SUCCESS, **175/175 tests passed**; PR [47535415955](https://github.com/xinghunbuxiu/nca/actions/runs/47535415955), job 145721614307, SUCCESS, **175/175 tests passed**. Both completed all 23 workflow steps.
- Boundary audit: calibration IDs disjoint=true; context families disjoint=true; calibration labels in target payload=false; target labels in target payload=false. Synthetic target outputs retained one CONFLICT and one UNKNOWN.
- Process/API boundary only, not an OS sandbox. The orchestrator remains trusted; no protection against same-UID process inspection or host compromise is claimed.
- No final-heldout data accessed. Report: experiments/NCA-3.0-LEXICON-02/SEGMENTATION-07-CALIBRATION-TARGET-PROCESS-ISOLATION-GATE-01.md.


## SEGMENTATION-08 calibration transfer and source drift audit — implementation submitted (2026-12-05)

- Added a separate evaluator subprocess that alone receives private target gold; calibration and target workers retain their SEGMENTATION-07 allowlisted inputs.
- Added nca/segmentation08_drift_audit.py, nca/segmentation08_drift_evaluator_worker.py, seven tests, and a deterministic synthetic runner.
- Evaluator compares each source's calibration posterior mean with its retrospective target empirical accuracy. It reports a descriptive gap; fewer than five answered target responses are marked INSUFFICIENT_TARGET_SAMPLE. The 0.20 gap threshold is diagnostic, not a significance test.
- Synthetic tests cover stable, degraded, and improved profiles; low sample warning; aggregate-only evaluator output; no target-gold leakage to target worker; immutable calibration posterior; correlation-group warning; and disjoint IDs/context families.
- CI workflow updated to include SEGMENTATION-08 tests and runner. Exact-head Push/PR verification pending.
- Fundamental limit: an unlabelled learner cannot identify correctness drift from response distribution alone. The evaluator's retrospective finding is possible only because it receives independently adjudicated target gold. This is not unsupervised drift detection or adaptive trust learning.
- Process/API separation only, not an OS sandbox. The trusted coordinator handles target gold. Final-heldout remains sealed.
- Report: experiments/NCA-3.0-LEXICON-02/SEGMENTATION-08-CALIBRATION-TRANSFER-DRIFT-AUDIT-01.md.


### SEGMENTATION-08 exact-head verification — passed (2026-12-05)

- Initial failure preserved in SEGMENTATION-08-CI-FAILURE-01.md: evaluator schema rejected coordinator's extra target-worker fields; 8/183 tests failed. Coordinator adapter corrected to send only target_id/response_pattern.
- Corrected PR workflow [47537437214](https://github.com/xinghunbuxiu/nca/actions/runs/47537437214), job 145727908122: SUCCESS, **183/183 tests passed**; all 24 steps completed, including SEGMENTATION-08.
- Synthetic profiles: stable calibration mean 0.833 / target accuracy 1.000 / gap +0.167; degraded 0.917 / 0.500 / -0.417; improved 0.250 / 1.000 / +0.750. Six synthetic target cases per source; descriptive threshold only, not statistically conclusive.
- Three-target-answer test returns INSUFFICIENT_TARGET_SAMPLE. Target gold is evaluator-only; no per-example correctness is returned. Calibration posterior remains unchanged by target stream.
- PR #42 remains Draft/Open/Unmerged. Final-heldout remains sealed. This is retrospective synthetic validation, not unsupervised drift detection or autonomous learning.


## SEGMENTATION-09 budgeted blind adjudication policy — implementation submitted (2026-12-05)

- Added `nca/segmentation09_adjudication_policy.py`, nine tests, deterministic synthetic runner, and report `SEGMENTATION-09-BUDGETED-BLIND-ADJUDICATION-POLICY-01.md`.
- Policy selects a limited number of target observations for independent adjudication using four transparent signals: source disagreement, UNSURE rate, source calibration posterior uncertainty (deduplicated by correlation group), and uncalibrated-source fraction.
- Equal-weight sum is a heuristic baseline, not probability of error, expected information gain, or learned optimal policy. One sample per context by default; prior adjudicated/pending IDs are skipped; ties are deterministic.
- Adjudicator packet contains only target ID, raw text, and neutral task prompt; it excludes source identities, responses, reliability estimates, scores, and reason codes.
- This stage only selects inquiries. It does not ingest answers, alter calibration posterior, or promote target labels. A later protocol must bind an independent answer to a committed inquiry digest and append immutable feedback before calibration reuse.
- Workflow updated for SEGMENTATION-09 tests and synthetic runner; exact-head CI pending. Final-heldout remains sealed.


### SEGMENTATION-09 exact-head verification — passed (2026-12-05)

- Corrected code/test/workflow head: 7923b26d2127369b450febbf0f767013cf0410d0.
- Push workflow [47539294987](https://github.com/xinghunbuxiu/nca/actions/runs/47539294987): SUCCESS, **192/192 tests passed**.
- PR workflow [47539300946](https://github.com/xinghunbuxiu/nca/actions/runs/47539300946): SUCCESS, **192/192 tests passed**.
- Budget-2 synthetic runner selected obs-02 and obs-03, which showed disagreement, UNSURE responses, reliability uncertainty, and uncalibrated sources. Blind packets excluded source identities, responses, scores, and reasons.
- Initial workflow YAML duplication failure preserved in SEGMENTATION-09-CI-FAILURE-01.md; corrected workflow passed both events.
- This validates deterministic query triage and packet separation only. No human adjudication was performed; no source posterior updated; no final-heldout data accessed. PR #42 remains Draft/Open/Unmerged.


- Follow-up integration audit aligned SEGMENTATION-09 with the actual SEGMENTATION-07 target-worker response schema, including validated `calibration_status`, and added an end-to-end join by target/context IDs. Integration-hardened PR workflow [47539547859](https://github.com/xinghunbuxiu/nca/actions/runs/47539547859): SUCCESS, **193/193 tests passed**. Push workflow [47539543268](https://github.com/xinghunbuxiu/nca/actions/runs/47539543268) also completed test and runner steps successfully. No adjudication answers were used.


## SEGMENTATION-10 append-only adjudication ledger — passed (2026-12-05)

- Added `nca/segmentation10_adjudication_ledger.py`, nine tests, synthetic runner, and report `SEGMENTATION-10-APPEND-ONLY-ADJUDICATION-LEDGER-01.md`.
- Blind inquiry packets are reduced to a canonical SHA-256 manifest binding inquiry ID, target ID, raw-text digest, and question.
- Each independent answer is an append-only hash-chained event bound to the manifest digest and inquiry/target IDs. Duplicate adjudicator answers and duplicate event IDs are rejected.
- Different adjudicators disagreeing remain CONFLICT; UNSURE remains UNKNOWN; agreement is not promoted to truth; single adjudication is not verified gold.
- Push [47539895811](https://github.com/xinghunbuxiu/nca/actions/runs/47539895811): SUCCESS, **202/202 tests passed**. PR [47539899825](https://github.com/xinghunbuxiu/nca/actions/runs/47539899825): SUCCESS, **202/202 tests passed**.
- Synthetic runner validated a conflict and an UNSURE event; ledger hash chain valid. No source calibration update occurred, no real human feedback was used, and final-heldout remains sealed.


## SEGMENTATION-11 adjudicator qualification and reference promotion — design opened (2026-12-06)

- Design: experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-ADJUDICATOR-QUALIFICATION-DESIGN-01.md.
- Research question: under what bounded conditions may SEGMENTATION-10 ledger responses become scoped adjudicated references for a later calibration experiment?
- Separates UNVERIFIED_EXTERNAL_RESPONSE, QUALIFIED_ADJUDICATOR_RESPONSE, ADJUDICATED_REFERENCE, CONFLICT, and UNKNOWN. Reviewer agreement and distinct IDs are explicitly not truth or proof of independence.
- Defines a qualification set isolated from Train, Validation, Target, and Final Held-out; blinded reference procedure; task/version-scoped qualification; class-wise metrics, ambiguity preservation, false-certainty, abstention, uncertainty intervals, and pre-registered thresholds.
- Defines append-only promotion events and leakage/process-boundary tests. No real adjudicator data, implementation, source calibration update, or final-heldout access.
- This is design-only; no CI or PASS claim. Next: review for circularity and leakage, then implement the isolated qualification/reference evaluator without changing SEGMENTATION-10 ledger semantics.


## SEGMENTATION-11 reference root-of-trust review — correction required (2026-12-06)

- Review: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-REFERENCE-ROOT-OF-TRUST-REVIEW-01.md`.
- Audit found a circularity risk in the initial design: a reference panel creates the qualification key, then candidate adjudicators are qualified by agreement with that panel, although the panel's own competence and independence are not independently established.
- Correction: panel consensus is not ground truth. Use evidence classes EXTERNALLY_ANCHORED/MECHANICALLY_CHECKABLE, EXPERT_REVIEWED/NON-GROUND-TRUTH, AMBIGUOUS/MULTI-VALID, and UNKNOWN/INSUFFICIENT-EVIDENCE. An anchor supports only the proposition it can actually verify; mechanical/synthetic competence does not transfer to natural-language adjudication.
- Separate protocol/schema competence, scoped anchored-task performance, expert-panel concordance, ambiguity handling, and unknown/abstention handling. Expert-panel concordance is descriptive, not an accuracy estimate.
- Require item-level provenance, anchor scope, reviewer/source/tool dependency disclosure, and a dependency graph with unknown edges retained. Distinct IDs or organizations do not prove independence.
- Sample-size/threshold rules remain unimplemented until estimands, precision/power objective, clustering, family coverage, and stopping rules are pre-registered. No arbitrary sample cutoff or aggregate accuracy score.
- SEGMENTATION-11 remains DESIGN ONLY. No implementation, human feedback, CI PASS, source calibration update, or Final Held-out access. SEGMENTATION-10 history is unchanged.


## SEGMENTATION-11 reference and qualification data contract — design recorded (2026-12-06)

- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-REFERENCE-DATA-CONTRACT-01.md`.
- Defines typed logical records: ReferenceItem, AnchorRecord, ReviewerJudgment, DependencyNode/Edge, ReferenceDecision, QualificationProtocol, and QualificationResult. This is a schema proposal, not runtime JSON Schema or implementation.
- Separates evidence classes EXTERNALLY_ANCHORED, EXPERT_REVIEWED_NON_GOLD, AMBIGUOUS_MULTI_VALID, and UNKNOWN_INSUFFICIENT_EVIDENCE. No GOLD status exists.
- Anchor records bind source digest, origin class, proposition scope, verification method/version, result, dependencies, and limitations. An anchor can support only the proposition its verification procedure entails.
- Reviewer identity is not independence. Dependency graph edges include SHARED_UPSTREAM and UNKNOWN; missing disclosures are not interpreted as independence.
- Qualification dimensions remain separate: protocol/schema compliance, anchored-task performance, expert-panel concordance, ambiguity preservation, and unknown abstention. Expert-panel concordance cannot independently qualify correctness.
- No numeric threshold or sample size is frozen; estimands, clustering, interval method, precision/power objective, and stopping rule must be pre-registered before unblinding.
- Defines append-only promotion records referencing SEGMENTATION-10 event/manifest digests; SEGMENTATION-10 is not mutated.
- Includes 15 minimum semantic validation cases and lists unresolved serialization, span-coordinate, access-control, dependency-disclosure, sampling, and interval-method decisions.
- Status remains PROTOCOL DESIGN ONLY. No implementation, human data, CI PASS, source calibration update, or Final Held-out access.


## SEGMENTATION-11 existing serialization/span convention audit (2026-12-06)

- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-EXISTING-CONVENTIONS-AUDIT-01.md` after inspecting SEGMENTATION-10 ledger, cognition, candidate discovery, and article learning source.
- Existing SEGMENTATION-10 digest profile is Python `json.dumps(ensure_ascii=False, sort_keys=True, separators=(",", ":"))` encoded UTF-8 and hashed with SHA-256. Raw text digests use exact UTF-8 bytes with no normalization. Preserve this behavior; do not rewrite old manifests/events.
- The existing helper does not declare a cross-language canonicalization standard/profile and does not explicitly reject NaN/Infinity. A versioned new profile plus cross-runtime golden byte vectors is still required for future distributed use.
- Existing text spans use zero-based, half-open Python Unicode code-point offsets over the exact decoded source string. This is explicitly documented in candidate discovery and enforced through Python slicing in cognition/article learning.
- SEGMENTATION-11 should bind span coordinate system, exact source digest, and decoding contract; validate source slicing; preserve raw bytes where byte identity matters; and provide explicit UTF-16/byte offset adapters rather than silently reinterpreting indices.
- Recommendation is to retain code-point offsets as the NCA text-span compatibility default. Astral-plane characters, combining marks, CRLF, and mixed Chinese/Latin must be included in cross-runtime test vectors.
- This is source inspection only. No code or historical ledger changed; no CI PASS, calibration update, human data, or Final Held-out access.


## NCA-3.0 SEGMENTATION-11 — canonicalization and qualification statistics decision record opened

- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`.
- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-CANONICALIZATION-AND-QUALIFICATION-STATISTICS-DECISION-01.md`.
- SEGMENTATION-10 digest behavior is explicitly frozen as legacy compatibility profile `NCA-JSON-PYTHON-LEGACY-01`; no historical event/manifest is reserialized or migrated.
- RFC 8785 JCS is the preferred SEG-11 candidate profile `NCA-JCS-SEG11-01`, not yet frozen or implemented. Adoption is gated on independent Python/Node golden-vector agreement, strict rejection cases, and recorded library/runtime versions. RFC 8949 deterministic CBOR remains an alternative, not selected.
- Existing span convention remains zero-based, half-open Unicode code-point offsets over exact decoded source; UTF-16 consumers require explicit conversion.
- Qualification metrics are separated into protocol/schema compliance, anchored task performance, expert-panel concordance, ambiguity preservation, and UNKNOWN abstention. Concordance is descriptive, never truth-based accuracy.
- Sampling and uncertainty must account for source/context-family clustering. Wilson intervals are limited to defensible independent Bernoulli samples; cluster bootstrap or exploratory/insufficient outcomes are required where appropriate.
- No arbitrary sample size or threshold was invented. Precision/power objective, estimands, cluster assumptions, interval method, and stopping rule must be preregistered before unblinding.
- Blinding roles and phase barriers are specified; process separation is not claimed to be a security boundary. Final Held-out remains sealed.
- Status: design proposal only; no runtime code, human data, cross-runtime test, CI pass, calibration update, or Final Held-out access.


## NCA-3.0 SEGMENTATION-11 — golden-vector corpus seed

- Added `experiments/NCA-3.0-LEXICON-02/fixtures/segmentation11/NCA-JCS-SEG11-GOLDEN-VECTORS-01.json` with seven positive canonical-string vectors, four raw-source byte-digest cases, and seven invalid-input cases.
- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-GOLDEN-VECTOR-CORPUS-DESIGN-01.md` describing scope, limitations, runtime protocol, and acceptance gate.
- Positive coverage includes UTF-16 property-key ordering (astral U+1F600 before BMP U+E000), Chinese, combining sequences, array order, control escaping, and safe integers.
- Raw-source fixtures explicitly distinguish NFC/NFD and LF/CRLF exact bytes.
- Initial fixture expected digests contained preparation mismatches for some final canonical strings; the file was corrected in a subsequent commit. The earlier incorrect fixture commit remains in Git history as an experiment/preparation error. The current fixture is the corrected version.
- Expected bytes/digests are still provisional: no independent RFC 8785 reference implementation or second runtime has verified them. No canonicalizer implementation or CI run is claimed.
- SEG-10 remains untouched; no cognition/learning module, source calibration, human adjudication data, or Final Held-out material is used.


## NCA-3.0 SEGMENTATION-11 — independent JCS runtime harness

- Added a pinned Python harness using `rfc8785==0.1.4` and a pinned Node harness using `canonicalize@5.1.0`; CI targets Python 3.11 and Node.js 22.
- Python tests cover seven positive canonical byte/digest vectors, four exact raw-source UTF-8 digests, and seven negative ingestion cases (duplicate keys, non-finite values, lone surrogates, unsafe integer).
- Node independently checks the seven positive vectors and four raw-source byte digests. Its negative-input parsing is explicitly not yet covered; native `JSON.parse` does not reject duplicate keys.
- Added isolated workflow `.github/workflows/segmentation11-jcs.yml`, scoped to the SEG-11 branch push and PRs targeting the research base branch.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-INDEPENDENT-JCS-RUNTIME-HARNESS-01.md`.
- Status: harness added, exact-head CI pending. No runtime PASS or cross-runtime conformance is claimed until both workflow jobs are observed passing. The profile remains provisional.
- No SEG-10, cognition/learning, calibration, human adjudication, or Final Held-out data was modified or accessed.


### Harness wiring correction and first CI dispatch
- A first local review found the Python harness fixture path pointed one directory too high. The incorrect path was committed, preserved in history, and corrected in a follow-up commit before any test result was claimed.
- Corrected Python fixture path now resolves under `experiments/NCA-3.0-LEXICON-02/fixtures/segmentation11/`; Node path was also checked against the same repository location.
- Exact corrected harness HEAD: `02d5aa991436fe7a97af143b808afe92de39d6e7`.
- GitHub Actions Push run `47611498604` was created for that exact HEAD; at the last check both `python-reference` and `node-reference` jobs were still QUEUED. No PASS/FAIL result is available yet.


## NCA-3.0 SEGMENTATION-11 — pinned upstream JCS and RFC Appendix B

- Added six upstream input/output cases (arrays, french, structures, unicode, values, weird) from `cyberphone/json-canonicalization`, pinned to commit `32a48195b9b20fe67b1795e39e4509f14d860b45`. Input and output Git blob identifiers are preserved in the fixture.
- Added 26 RFC 8785 Appendix B IEEE-754 binary64 bit-pattern samples. Both runtimes reconstruct the exact binary64 values from hex bytes before serialization; non-finite values are expected to reject.
- Workflow run `47613042532`: Python and Node jobs SUCCESS for the six upstream corpus cases and 26 Appendix B cases, in addition to the original seed checks.
- Added a duplicate-aware Node strict JSON ingestion check using pinned `jsonc-parser@3.3.1`; it checks duplicate keys, syntax errors, lone surrogates, and unsafe integers before canonicalization. Its dedicated CI run `47613088841` is pending at this state entry.
- Upstream and Appendix B corpus PASS is limited to these checked cases. No full RFC conformance, 100-million-number corpus run, profile freeze, or production digest helper is claimed.
- SEG-10 and cognition/learning remain untouched; Final Held-out remains sealed.


### Strict Node ingestion CI result
- Dedicated run `47613088841` completed: `python-reference` SUCCESS and `node-reference` SUCCESS.
- Node strict-ingestion cases now pass for the full seven-case negative fixture, including duplicate keys and lone surrogates. The duplicate-aware parser is used only to validate JSON input; JCS serialization remains delegated to `canonicalize@5.1.0`.
- This closes the first strict-ingestion parity check for the current negative fixture, but not a general proof of parser security or a complete JSON/I-JSON conformance suite.


### Exact latest validation after strict Node parser integration
- Workflow run `47613144335` at the documentation-synchronized branch head completed with both `python-reference` and `node-reference` SUCCESS.
- Node now uses pinned `jsonc-parser@3.3.1` for strict syntax/duplicate-key checks and passed all seven negative fixture cases; `canonicalize@5.1.0` remains the serializer.
- Current result covers the manually authored seed, six pinned upstream cases, 26 Appendix B binary64 cases, four raw-source digest cases, and seven invalid-input cases. It is still a bounded corpus, not full RFC conformance.


## NCA-3.0 SEGMENTATION-11 — deterministic binary64 differential

- Added a deterministic xorshift64* generator with fixed seed `0x4E43415345473131`; it collects exactly 10,000 finite IEEE-754 binary64 patterns and excludes NaN/infinity from the positive corpus.
- Python reconstructs each value from its exact 8-byte representation and serializes with pinned `rfc8785==0.1.4`. A Node runner reconstructs the same words and serializes with pinned `canonicalize@5.1.0`; Python compares the ordered canonical token arrays byte-for-byte.
- The Python CI job now provisions Node.js 22 and the pinned Node canonicalizer so the cross-runtime comparison is performed within one job. The independent Node golden-vector job remains.
- Test output records seed, generator, sample count, input-word SHA-256, canonical-token SHA-256, and exact-match status.
- Protocol record: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-DETERMINISTIC-BINARY64-DIFFERENTIAL-01.md`.
- CI result is pending; do not claim a pass until the workflow run for the current branch head is inspected.
- This remains a bounded differential sample. The upstream 100-million-value corpus has not been run; no JCS profile freeze or production helper is authorized.
- SEG-10, cognition/learning behavior, calibration, adjudication data, and Final Held-out remain untouched.


### Deterministic binary64 differential — CI result and correction history

- First differential attempt at commit `c686a74eca8d0490d8f82512a425a2e1fd072444` failed in Python test `test_deterministic_binary64_cross_runtime_differential`: stdin framing encoded literal backslash+n rather than newline separators, so the Node runner rejected the input. This failure is retained as experiment evidence.
- Corrected newline framing in commit `1bc2e3ca08556ed81b0bb84124e2166f21143577`.
- Workflow run `47613507705` for the corrected commit completed with both `python-reference` and `node-reference` SUCCESS.
- The Python job ran six test methods, including the 10,000-value cross-runtime differential. Exact results: input-word SHA-256 `c25cac556603bc9604edf561481f2580275297913344eca846690feb119cc90a`; canonical-token SHA-256 `55623bdd8238180d19bf71cc99a79107f5817f06293e3675f01f1e09633fd6e3`; `cross_runtime_exact_match=true`.
- Runtime: Python 3.11.18 with `rfc8785==0.1.4`; Node v22.23.5 with `canonicalize@5.1.0`.
- This is a deterministic 10,000-finite-value differential PASS, not full RFC conformance. The official 100-million-value corpus remains unrun. Profile remains PROVISIONAL.


## NCA-3.0 SEGMENTATION-11 — official ES6 number corpus prefix verified

- Reproduced the upstream cyberphone JSON Canonicalization Scheme number sequence locally in `experiments/segmentation11_official_es6_number_corpus.mjs`.
- Generator contract: 200 fixed binary64 patterns; 2,000 consecutive positive subnormal bit patterns; then SHA-256 chained 32-byte blocks interpreted as little-endian uint64 values, skipping zero and non-finite values.
- CI run `47614750150` on head `ccf53ac2454a7f2370dd4d06236ac747ed7bda25`: Python reference SUCCESS; Node reference SUCCESS.
- Node 22.23.5 reproduced the exact official uncompressed prefix bytes and SHA-256 at 1,000, 10,000, and 100,000 lines. Final 100,000-line result: 4,031,728 bytes; SHA-256 `22776e6d4b49fa294a0d0f349268e5c28808fe7e0cb2bcbe28f63894e494d4c7`.
- This verifies the local generator and the 100,000-line prefix. It is not a 1-million or 100-million line run and does not alone prove complete JCS conformance.
- Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-OFFICIAL-ES6-CORPUS-REPRODUCTION-01.md`.
- JCS remains PROVISIONAL. SEG-10, cognition/learning, adjudication, calibration, and Final Held-out remain untouched.


### Official ES6 number corpus — next scale-up

- The 100,000-line prefix generator reproduced the upstream published hashes and byte counts in CI run `47614750150` (both Python and Node jobs SUCCESS).
- The generator now writes bounded 4,096-line buffers rather than retaining the entire generated output in memory.
- CI has been extended to 1,000,000 lines, including the published 1m checkpoint (40,357,417 bytes; SHA-256 `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16`).
- Run `47614822613` for the million-line change was queued at the time of this state update. No 1m result is claimed yet.
- The 10m and 100m stages remain deliberately unrun. JCS remains PROVISIONAL.


## SEGMENTATION-11 — official ES6 number corpus 1m checkpoint

- Exact workflow run: [47614867347](https://github.com/xinghunbuxiu/nca/actions/runs/47614867347), head `3d1e7841657c6f2d0ee645a481ccd3ad7c3a772e`.
- Both `node-reference` and `python-reference` jobs SUCCESS; the Node 1,000,000-line reproduction step SUCCESS.
- Published checkpoints through 1,000,000 lines verified by generator assertions. 1m: 40,357,417 bytes; SHA-256 `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16`.
- 10m and 100m checkpoints remain unrun; full 4.04 GB corpus not generated. JCS profile remains PROVISIONAL.
- This is a serialization/corpus reproduction result only, not cognition or learning evidence. SEG-10, production cognition/learning, calibration, adjudication, and Final Held-out remain untouched.


## SEGMENTATION-11 — anchored task taxonomy and pilot design

- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-ANCHORED-TASK-TAXONOMY-AND-PILOT-DESIGN-01.md`.
- Separates P0 protocol mechanics, P1 natural-text source alignment with exact-source/offset anchors, P2 linguistic segmentation judgment as expert-reviewed non-gold, and P3 ambiguity/UNKNOWN handling.
- P1 anchors entail source identity and exact code-point offsets only; they do not establish semantic segmentation correctness.
- Recommends separate P0/P1 anchored and P2/P3 descriptive tracks; no pooled accuracy score, threshold, sample size, human data, or qualification assignment.
- Pilot remains design-only/EXPLORATORY_ONLY until sampling frame, source-family clustering, access controls, and precision/power plan are frozen.
- No SEG-10, SEG-06, production cognition/learning, or Final Held-out changes/access.


## SEGMENTATION-11 — P1 sampling and corpus governance proposal

- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-P1-SAMPLING-AND-CORPUS-GOVERNANCE-PROPOSAL-01.md` as a PROPOSAL ONLY; no corpus was acquired and no rights review or human evaluation was performed.
- Proposes a bounded Simplified Chinese + English exploratory scope, analyzed separately, with informational and public-domain literary prose as separate candidate strata. These are recommendations, not frozen decisions.
- Defines source artifact / source family / item hierarchy; family-level clustering; conservative treatment of probable duplicates and UNKNOWN lineage; exact-byte digests; strict UTF-8 decoding; no Unicode or newline normalization; Unicode code-point offsets.
- Defines license/permission eligibility, source provenance metadata, deterministic unique/repeated/absent excerpt generation, context-window restrictions, blinding, custody manifests, and reporting fields.
- Leaves language/genre approval, license policy, family-similarity method, per-family item cap, source-size/window fallback, pilot budget/stopping rule, and evaluator separation OPEN for a later versioned approval.
- No performance threshold, sample size, qualification result, SEG-10 mutation, SEG-06 update, production cognition/learning change, or Final Held-out access.


## SEGMENTATION-11 — P1 synthetic source-alignment harness (implementation; CI pending)

- Added deterministic synthetic fixture generator: `experiments/generate_segmentation11_p1_fixtures.py`.
- Added Python independent integrity/mutation tests: `experiments/test_segmentation11_p1_fixtures.py`; covers unique/repeated/absent, overlapping matches, combining marks, astral characters, CRLF, source/excerpt digests, wrong offsets, wrong class, and source mutation/normalization detection.
- Added independent Node verifier: `experiments/segmentation11_p1_verify.mjs`; converts JavaScript UTF-16 indices to Unicode code-point offsets and checks digests, exact occurrences, classes, and span slices.
- Wired both into `.github/workflows/segmentation11-jcs.yml`; exact-head CI is pending. Synthetic fixtures are protocol-mechanics evidence only, not natural-text language competence.
- No external corpus acquisition, human/candidate data, qualification, SEG-10 mutation, SEG-06 update, production cognition/learning change, or Final Held-out access.


## SEGMENTATION-11 — P1 candidate submission contract and independent evaluator

- Contract: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-P1-CANDIDATE-SUBMISSION-AND-EVALUATION-CONTRACT-01.md`.
- Evaluator: `experiments/segmentation11_p1_evaluator.py`; candidate response is schema-checked, while the evaluator independently recomputes all exact occurrences from the frozen manifest.
- Outcome classes remain separate: exact match, missing response, duplicate response, unknown task, malformed response, source digest mismatch, coordinate mismatch, wrong occurrence class, wrong offsets, and wrong spans.
- Candidate spans use zero-based, half-open Unicode code-point offsets. Overlapping matches are counted. No Unicode/newline normalization is performed.
- Adversarial tests: `experiments/test_segmentation11_p1_evaluator.py`, including astral-offset shift, NFC/NFD substitution, omitted/fabricated repeated offsets, wrong class, digest substitution, duplicate/missing/unknown responses, boolean offsets, extra keys, and duplicate manifest IDs.
- Exact-head CI run [47631467402](https://github.com/xinghunbuxiu/nca/actions/runs/47631467402), SHA `18320922d97550657ba2feb2eb160d2a0e821827`: Python and Node jobs both SUCCESS; Python evaluator adversarial test step SUCCESS.
- This validates evaluator behavior against the nine synthetic fixtures only. No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 mutation, production cognition/learning change, or Final Held-out access. Candidate qualification remains NOT_ASSIGNED.
- Previous pending notes are retained as historical state entries; this later entry records their subsequent validation.


## SEGMENTATION-11 — P1 candidate package / sealed answer-key isolation

- Added `experiments/segmentation11_p1_package.py`: builds two distinct artifacts from the synthetic fixture manifest. Candidate-visible package contains task ID, language, exact source, source digest, excerpt, excerpt digest, coordinate system, and FULL_SOURCE context policy; it omits expected offsets and occurrence class.
- Evaluator-only answer key contains the independently recomputed class and offsets and binds to the candidate package digest. The package digest uses explicitly named local canonical-JSON SHA-256 profile `NCA-SEG11-P1-CANONICAL-JSON-SHA256-01`; it is not JCS, not a digital signature, and not an authenticity/trust anchor.
- Added `experiments/segmentation11_p1_package_evaluator.py`: verifies package digest, answer-key binding, task identity/order, exact source/excerpt digests, and recomputes every answer before evaluating submission schema v02.
- Added `experiments/test_segmentation11_p1_package_isolation.py`: verifies no answer leakage in public package, all nine correct cases, package mutation, answer-key mismatch/tampering, cross-package submission, and duplicate task IDs.
- Exact-head CI run [47638575774](https://github.com/xinghunbuxiu/nca/actions/runs/47638575774), SHA `27f8c4c9fa0563ab227847ab754a94b1cce98f3e`: Python and Node jobs SUCCESS; P1 package-isolation adversarial tests SUCCESS.
- This is an artifact-separation and integrity-binding implementation on nine synthetic fixtures only. It does not provide access control or prevent a person with repository access from reading a generated key. The operational blind workflow still needs separate custody/storage, authorized evaluator access, immutable submission intake, and audit controls.
- No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 mutation, production cognition/learning change, or Final Held-out access.


## SEGMENTATION-11 — P1 append-only blinded submission intake

- Added `experiments/segmentation11_p1_intake.py`: intake validates strict UTF-8 JSON envelope, submission ID safety, schema, and exact candidate-package digest binding; it does not evaluate candidate answers.
- Intake creates a unique per-submission directory with exclusive creation, stores exact submitted bytes without rewriting, and emits a receipt with raw-byte SHA-256, byte length, package digest, host-reported timestamp, and `NOT_EVALUATED` status.
- Duplicate IDs, path traversal IDs, package mismatch, extra envelope fields, and invalid UTF-8 are rejected. Existing submissions are not overwritten. Partial artifacts after an I/O failure are intentionally preserved for forensic review.
- Added `experiments/test_segmentation11_p1_intake.py` covering exact-byte preservation, digest receipt, duplicate ID, package mismatch, path traversal, extra fields, and invalid UTF-8.
- Exact-head CI run [47638761389](https://github.com/xinghunbuxiu/nca/actions/runs/47638761389), SHA `19155c99d21cf7abd994d327699a3fa3b29b4833`: Python and Node jobs SUCCESS; all six intake tests passed.
- Trust boundary: intake-host timestamp is not independently attested; directory permissions are best-effort local filesystem controls, not a hardened access-control service. The answer key must remain in separate evaluator-controlled storage. No secure timestamp, identity proof, remote custody, immutable/WORM storage, or independent audit service is implemented.
- Still synthetic-only; no real corpus, human candidates, qualification, threshold, SEG-10/SEG-06 mutation, production cognition/learning change, or Final Held-out access.


## SEGMENTATION-11 — P1 run freeze and evaluator-unseal lifecycle (CI validation pending)

- Added `experiments/segmentation11_p1_run_lifecycle.py`: run opening binds a run ID to the candidate package digest; freeze writes a manifest binding submission IDs, raw submission digests, receipt-file digests, byte lengths, and the close sequence; evaluator unseal requires the exact manifest digest and rechecks frozen submission/receipt bytes.
- Intake now accepts an optional `--run-dir`; when supplied, it checks the run/package binding and rejects intake after freeze. Operationally, each run must use a dedicated intake directory.
- Added nine adversarial lifecycle tests and wired them into the Python CI job. Coverage includes post-freeze intake, duplicate freeze, unseal-before-freeze, post-freeze submission/receipt mutation, wrong package, duplicate ID, and event-chain tampering.
- Protocol note: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-P1-RUN-FREEZE-AND-EVALUATOR-UNSEAL-PROTOCOL-01.md`.
- Limits: single-writer local-filesystem prototype; no cross-process intake/freeze lock, secure custody, WORM storage, trusted timestamp, authenticated identity, signature, or independent audit. Hashes are not authenticity or secrecy. The answer key remains out-of-band.
- Exact-head CI result pending. No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 mutation, production cognition/learning change, or Final Held-out access.

- Exact-head validation: HEAD `5eb4ced0cb3b756bf1e3ce2848f3dfbe67dfcf27`, Push CI run [47639315596](https://github.com/xinghunbuxiu/nca/actions/runs/47639315596) completed SUCCESS; Python and Node jobs SUCCESS. The new run-lifecycle adversarial test step and existing intake step both passed. This validates the local prototype only; the operational limits above remain.

- Edge-case hardening attempt CI run [47645290973](https://github.com/xinghunbuxiu/nca/actions/runs/47645290973) FAILED on one newly added test fixture: the test wrote the two-character literal `\\n` instead of a JSONL newline, so JSON parsing raised `Extra data` before the intended state-machine assertion. All other 12 lifecycle tests passed; existing Python/Node steps otherwise had no reported failures. The fixture was corrected in commit `78f2db4a65b147903a9d93dd0f48b009a9d62dc8`; exact-head rerun pending. This failure is retained as an experiment record.


## SEGMENTATION-11 — P1 lifecycle hardening and custody runbook

- Hardening changes: freeze now rejects any non-directory/symlink/partial intake entry, requires directory name = safe receipt submission ID, validates package and raw-byte receipt digest; unseal verifies exact frozen-manifest file digest plus canonical manifest digest, run/package binding, and submission count; lifecycle accepts only OPENED, OPENED→FROZEN, OPENED→FROZEN→UNSEALED.
- Supported intake CLI now requires `--run-dir`, so ordinary CLI use cannot omit run/package/freeze checks. The importable function keeps optional `run_dir` only to preserve isolated legacy unit fixtures; this is not an access-control boundary.
- Added four edge-case tests: partial intake blocks freeze, directory/receipt ID mismatch, frozen-manifest byte mutation blocks unseal, and unknown lifecycle transition rejected.
- CI history: run `47645290973` FAILED because the new test fixture wrote literal `\\n` instead of newline; corrected in `78f2db4a65b147903a9d93dd0f48b009a9d62dc8`. Exact-head run `47645337769` at that correction commit passed both Python and Node jobs. Later documentation/current-state commits triggered exact-head validation pending.
- Added `SEGMENTATION-11-P1-OPERATIONAL-ROLE-SEPARATION-AND-CUSTODY-RUNBOOK-01.md`: candidate, intake custodian, key custodian, evaluator must be distinct; independent witness recommended; defines access timing, storage boundaries, incident handling, and real-pilot authorization gates.
- Still not secure custody: no ACL enforcement, account authentication, encryption, WORM, independent timestamp, inter-process intake/freeze lock, or trusted witness service. No real corpus, human candidate, qualification, threshold, or Final Held-out access.

- Final exact-head validation for this hardening batch: HEAD `78900a6f1c9baf42a3fded6b087633bf466d7234`, CI run [47645489535](https://github.com/xinghunbuxiu/nca/actions/runs/47645489535) completed SUCCESS; Python and Node jobs both SUCCESS, including all 13 lifecycle tests. Compare to research baseline: ahead 124 / behind 0. This run validates the code/documentation state at that exact SHA; the role-separation runbook remains operational guidance, not implemented ACL enforcement.


## SEG-11 P1 lifecycle audit follow-up — validation pending

- At commit `f294da7b6bac76920caee03f12d785d7b25dbe8c`, freeze now fails closed if a `frozen-manifest.json` exists without a corresponding `RUN_FROZEN` event. This treats a crash-interrupted freeze as an abandoned run: preserve its artifacts and open a new run; do not delete or overwrite the orphan.
- Unseal now validates the manifest submission list shape, safe submission IDs, non-symlink intake root and submission directories, and regular non-symlink submission/receipt files before reading them.
- Added three adversarial tests in `5e7da9182c995ee7826ae2760fee38d4c092ae31`: orphan manifest blocks retry without modifying evidence; symlinked submission file blocks unseal; path-traversal submission ID blocks unseal.
- Exact-head CI for `5e7da9182c995ee7826ae2760fee38d4c092ae31` has not yet appeared in the Actions run listing at review time. Do not treat these changes as validated until the exact-head Python and Node jobs pass.
- Known limitations remain: single-writer prototype, no inter-process lock, no authenticated identities/ACL, no trusted timestamp, no WORM or external witness custody. This patch does not close the concurrent intake/freeze race.


- Validation history for this follow-up: CI #47647469718 on code/test commit `5e7da9182c995ee7826ae2760fee38d4c092ae31` FAILED only in the new unsafe-manifest-ID test because the test wrote literal backslash+n bytes into JSONL, causing JSON parse failure before the path validation assertion. The other 15 lifecycle tests passed and Node job passed. Corrected all three newline byte literals in `18548bd4d8e66bcf4dcf261ae919de59db98f000`; exact-head CI #47647583984 was queued at the time of this update. The failed run is retained; do not count the fix as passed until CI completes.


## SEG-11 P1 Intake/Freeze mutual exclusion — CI pending

- Added `lifecycle_lock(run_dir)` using atomic exclusive file creation (`O_CREAT|O_EXCL`) on the run's local filesystem. Both supported run-bound intake and freeze now acquire this same lock for the full critical section, including intake write/receipt creation and manifest/event creation.
- Lock contention fails closed. A process crash can leave a stale lock; no automatic stale-lock deletion/recovery is implemented. Preserve the run and escalate/manual review; use a new run rather than guessing whether an operation completed.
- Added tests for intake blocked by an existing lock, freeze blocked by an existing lock, and lock cleanup after an exception. This is cross-process exclusion on a cooperating local filesystem, not distributed locking and not safe to assume on arbitrary network filesystems.
- Implementation commits: `a2b8c17` lock primitive/freeze integration; `4f5e7b9` intake integration; `5ddb7a5` lifecycle tests; `99ae060` intake lock test. Exact-head CI pending.
- Legacy Python `accept(..., run_dir=None)` still exists only for isolated historical tests and bypasses run-level locking; supported CLI requires `--run-dir`. Do not use that legacy path for any real pilot.


## SEG-11 P1 frozen-run audit export — exact-head CI PASS

- Added `experiments/segmentation11_p1_audit_export.py` with `export` and offline `verify` commands. The export contains exact frozen-manifest bytes, event ledger, raw candidate submission bytes, and intake receipt bytes, plus a sorted inventory of path, byte length, and SHA-256.
- ZIP output is deterministic at the entry level (stored entries, sorted names, fixed DOS timestamps and regular-file mode). The verifier rejects duplicate names, traversal/absolute paths, non-regular file types, inventory omissions/additions, entry mutation, invalid event chains, manifest digest mismatch, and broken freeze/submission/receipt bindings.
- The bundle excludes answer keys, candidate identity mappings, evaluator identity, and private source metadata. Export requires the run to be exactly OPENED→FROZEN and therefore must occur before evaluator unseal.
- Added four tests: export/offline verification, tampered entry, duplicate ZIP name, and traversal path. First CI attempt #47648977037 FAILED because the verifier rejected a normal ZIP entry whose external attributes omitted Unix file-type bits; the tamper test consequently failed at ZIP metadata validation rather than inventory digest validation. Corrected this in `a702aa912d1067839bedbdc2f053fa6ffe7ab54f`: accept absent type bits or regular files, still reject symlinks/special files.
- Exact-head CI #47649032462 on `a702aa912d1067839bedbdc2f053fa6ffe7ab54f`: Python and Node jobs both SUCCESS; audit-export tests 4/4 passed. The initial failure is retained as evidence.
- Security boundary: hashes and the inventory are unsigned; they detect accidental or post-export modification relative to the bundle inventory, not malicious replacement of both data and inventory. The archive digest and event-chain head must be retained independently by an external witness. Export from the same host cannot prove the host's original records were truthful. This remains a local prototype, not WORM custody, signature, trusted timestamp, or independent witness service.
- No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 mutation, production cognition/learning change, or Final Held-out access.


## SEG-11 P1 independently signed witness receipt — implementation / validation status

- Added `experiments/segmentation11_p1_witness_receipt.py`. A witness host first verifies the frozen audit ZIP, then creates a receipt binding run ID, archive SHA-256 and byte length, frozen-manifest digest, event-chain head, witness label, public-key fingerprint, host-reported UTC time, and external custody reference. It signs the canonical receipt bytes with a witness-controlled RSA PEM private key using the OpenSSL CLI.
- Offline verification checks the detached signature, supplied public-key fingerprint, and all receipt-to-archive bindings. The witness private key is not stored in the repository; verifiers must obtain the public key/fingerprint through an authenticated channel independent of the archive.
- Added tests for signed round-trip, receipt modification, archive substitution, and wrong public key. Initial CI #47649911011 passed Python and Node; its witness test module ran 11 tests because the first test class inherited the audit-export test class and rediscovered those four tests. The test suite was then cleaned up to isolate four witness-specific tests in commit `c9a43829bf2b7783149babec6813fae8d64d7c2f`; exact-head CI for this cleanup must be checked before marking that exact head green.
- Protocol documentation now includes witness-side key setup, receipt creation, and offline verification commands.
- Trust limits: signature proves possession/use of a private key, not the real-world identity of its holder. Key-to-identity binding and public-key distribution must be authenticated out of band. Timestamp is witness-host-reported, not trusted time. Custody reference is an operator label, not proof of WORM storage. No key revocation, HSM, timestamp authority, remote witness service, or identity provisioning exists.
- No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 change, production cognition/learning change, or Final Held-out access.


## SEG-11 P1 signed independent witness receipt — strict verification CI PASS

- Witness receipt tool: `experiments/segmentation11_p1_witness_receipt.py`. Witness verifies the frozen audit ZIP before signing a canonical receipt with a witness-controlled RSA PEM key via OpenSSL.
- Receipt binds run ID, archive SHA-256 and byte length, frozen-manifest digest, event-chain head, witness label, public-key fingerprint, host-reported time, and external custody reference. Offline verification checks the detached signature, key fingerprint, and every archive binding.
- Output creation uses exclusive file creation to avoid overwriting existing artifacts or following output symlinks; receipt and signature paths must differ. Private/public key, receipt, and signature inputs are checked as regular non-symlink files where applicable.
- Strict RSA signature length is checked against the public modulus before OpenSSL verification. This closes an observed edge where OpenSSL's digest verification accepted an otherwise valid RSA signature with an appended byte.
- Preserved CI failures:
  - #47650191247 failed because the newly added signature-mutation test showed OpenSSL accepted a trailing byte. This was a real verifier gap.
  - #47650323885 ran the length-check fix but the test still expected OpenSSL's error string; the implementation correctly rejected earlier on signature length. The test expectation was corrected.
- Exact-head CI #47650377083 at test commit `4b7b9919d07476860080806056b78993c889b72d`: Python and Node jobs SUCCESS; seven witness-specific tests passed, including signature mutation, wrong key, archive substitution, receipt mutation, same output path, symlink output, and round trip.
- Earlier CI #47649911011 passed but initially rediscovered inherited audit-export tests (11 tests total); the witness test class was refactored to standalone tests. #47650013705 passed the refactor; #47650128639 passed output-path/key hardening before signature-length hardening.
- Key fingerprint and identity mapping must be distributed/authenticated out of band. Signature authenticates use of a key, not the real-world identity of its holder. Witness time remains host-reported, custody reference remains an operator label, and there is no HSM, key revocation, trusted timestamp authority, WORM service, or remote identity provisioning.
- No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 change, production cognition/learning change, or Final Held-out access.

## SEG-11 P1 independent witness-side archive verifier — exact-head CI PASS

- The witness receipt module now contains verify_witness_archive(), a separate parser/validator that does not import or call the Intake-side segmentation11_p1_audit_export.verify(). It independently checks ZIP entry safety and uniqueness, inventory membership/digests, exact frozen manifest digest, event hash chain and OPENED→FROZEN sequence, run/package/freeze-event bindings, submission IDs, raw submission envelope, receipt bindings, and rejects any file outside the frozen manifest's expected path set.
- Receipt creation and receipt verification both use this independent witness verifier. The test suite cross-checks its results against the exporter verifier and adds an adversarial archive with a self-consistent inventory entry at an unexpected semantic path.
- Preserved CI #47650769398: failed because the new verifier referenced the safe submission-ID regex without defining it in its own module. Added the missing definition in 9db02cbc0ee5343c6bc732cbaca7c233361f3fe4.
- Exact-head CI #47650807940 at 9db02cbc0ee5343c6bc732cbaca7c233361f3fe4: Python and Node jobs SUCCESS; independent witness test module 9/9 passed, including exporter cross-check and unexpected-path rejection. The earlier failure remains recorded.
- This is an independent implementation, not a separate organization or independently authored assurance. Both verifiers are in the same repository and authored within this project; common design assumptions remain possible. For stronger assurance, the witness should run a separately maintained verifier build/source review on its own machine and preserve the code/version digest with the signed receipt.
- No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 change, production cognition/learning change, or Final Held-out access.
## SEG-11 P1 witness verifier source-version binding — validation in progress

- Signed witness receipts now include verifier ID and SHA-256 of the exact witness verifier source file used to create the receipt. Verification checks that the recorded digest is syntactically valid and reports both the recorded digest and the current verifier digest; it does not reject historical receipts solely because the verifier source has since changed.
- This preserves historical verifiability while allowing operators to identify/retrieve the exact verifier version. The source digest is signed as receipt content; it is not itself a trusted code-signing chain.
- Exact-head CI #47651114751 for commit 9e4aa5f3fe27b0a47e1837b89db17b83c4aefce6: Python job SUCCESS, including the witness suite; Node job was queued at this state-recording point.
- No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 change, production cognition/learning change, or Final Held-out access.
## SEG-11 P1 witness verifier source-version binding — exact-head CI PASS

- Signed receipts record verifier ID and the exact verifier source-file SHA-256. Verification validates the recorded digest format and reports the recorded digest, current verifier digest, and match flag. A source-version mismatch does not invalidate an otherwise valid historical signature; it identifies the need to retrieve/review the historical verifier for exact reproduction.
- Exact-head CI #47651282247 at test commit 9ac06e812ebc58bf2bf67d5a2465eff5586298fe: Python and Node jobs SUCCESS; witness receipt/verifier module 10/10 passed. This includes historical verifier digest compatibility, independent archive cross-check, unexpected semantic path rejection, signature mutation, wrong key, archive swap, receipt tampering, output collision/symlink, and signed round trip.
- This is code-path separation only. The exporter and witness verifier remain in one repository and share protocol assumptions; independent authorship and an external organization are still required for stronger assurance.
- No real corpus, human candidate, qualification, threshold, SEG-10/SEG-06 change, production cognition/learning change, or Final Held-out access.

## SEG-11 P1 — mandatory witness receipt gate (latest exact-head CI passed)

- Added `experiments/segmentation11_p1_witness_gate.py`: under the run lifecycle lock it independently verifies the witness archive and signed receipt, checks run ID / frozen-manifest / frozen event-chain bindings against the local run, and appends `WITNESS_RECEIPT_VERIFIED`.
- Strict `unseal_for_evaluator()` now requires OPENED→FROZEN→WITNESS_RECEIPT_VERIFIED; the supported lifecycle CLI requires archive, signed receipt, detached signature, and trusted public key, records the witness event, then unseals.
- The old unwitnessed helper remains only as explicitly named `unseal_for_evaluator_legacy()` for historical synthetic compatibility tests. It is not exposed by the CLI.
- Added four gate tests: missing witness event rejected; valid signed witness event permits strict unseal; malformed signature cannot create a witness event; duplicate receipt recording rejected. Python workflow step added.
- Limitation: hash-chained local event records are not authenticated against a privileged filesystem writer. This is not hardened custody, authenticated operator identity, WORM, or trusted timestamping. Public-key fingerprint and witness identity binding remain out-of-band.
- No real corpus, human candidate, qualification threshold, Final Held-out access, SEG-10/SEG-06 change, or production cognition/learning change.


### Witness-gate exact code-head validation

- Code head: `c755c7334a822237c623e177bd4eebbccde47121`.
- Exact-head Push CI #47652634718: Python SUCCESS and Node SUCCESS.
- Lifecycle tests: 18/18; audit export tests: 4/4; independent witness receipt tests: 10/10; new mandatory witness-gate tests: 4/4.
- The earlier first attempt #47652581862 failed only because the legacy pre-freeze test diagnostic changed; correction is in the validated code head and the original failure remains in DEVELOPMENT_LOG.
- Subsequent documentation-only commits record this result; those later docs commits do not have their own exact-head CI claim.

- Latest documentation-updated HEAD: `1e039ea7a3a5251f78ffc019f200d8076bc0889a`; exact-head Push CI #47652743034 passed both Python and Node jobs.


## SEG-11 P1 — witness-gate adversarial hardening (CI pending)

- Finding: previous strict unseal trusted the WITNESS_RECEIPT_VERIFIED event without re-reading the signed witness artifacts. An archive/receipt/signature changed after event recording could therefore evade point-of-release verification.
- Fix: strict unseal now requires the archive, signed receipt, detached signature, and trusted public key again. Under lifecycle lock it re-runs independent archive and RSA receipt verification, compares current archive/receipt/signature digests to the recorded event, and checks run ID, manifest digest, public-key fingerprint, and frozen event-chain head before evaluator release.
- Artifact paths must be regular non-symlink files.
- Added adversarial tests for archive mutation, signature mutation, receipt mutation after witness recording, and valid signed receipt from a different run. Existing tests cover no-witness rejection, valid release, invalid signature, and replay rejection.
- Important residual boundary: a privileged writer able to rewrite the local event ledger and recompute its hash chain can forge a local witness event. This local prototype is not authenticated WORM storage or a hardened custody service. External witness key custody and independent retention remain mandatory assumptions.
- Exact-head CI is pending; do not claim this hardening passed until verified.


### First adversarial hardening validation and follow-up

- Exact code/documentation HEAD `89c39a9ede147f39528a52d3d6bba889f3a8057a`: CI #47653571137, Python SUCCESS and Node SUCCESS. The mandatory witness-gate suite passed 8/8; independent witness receipt suite 10/10; audit export suite 4/4.
- Additional path-safety finding: witness-gate run ID was joined to the run root before applying the lifecycle's safe-ID validator. Added early `_safe_run_id()` validation and a path-traversal regression test. This follow-up is in `e3c6aa32f3fb5e04624ad99f247734715c1b0a80`; its exact-head CI is pending.


### Additional witness metadata binding (CI pending)

- Witness gate now validates the run ID before constructing the run-directory path; a regression test rejects `../outside`.
- Strict unseal compares event-recorded witness identity, verifier ID/source digest, custody reference, timestamp-trust label, and public-key fingerprint against values re-read from the cryptographically verified signed receipt.
- Added a test that modifies the witness identity in the local event and recomputes the event hash; strict unseal must reject the signed-receipt mismatch.
- Newest code/test/doc changes are not yet covered by the earlier green CI #47653571137. Latest exact-head CI must be checked.


## SEG-11 P1 — concurrent evaluator release and crash-state tests (validation pending)

- Latest prior exact-head baseline 5f3ebd1f92c764cf4f91c7828f8493e10c8e5811 passed CI #47653873773: Python and Node jobs both SUCCESS.
- Added process-level race test: two independent OS processes wait on a shared start event and call strict unseal for the same run. Required invariant: exactly one EVALUATOR_UNSEALED event and exactly one successful release; the competing request must fail closed.
- Added simulated crash-state test after WITNESS_RECEIPT_VERIFIED but before evaluator unseal. A stale lifecycle lock must block release, remain present, and leave the event sequence unchanged. No automatic stale-lock cleanup or recovery.
- Added retry-after-unseal test: if the unseal event was appended but the caller retries, a second release must not be issued.
- Test commit: d8efd43d699a3c71d48978c9814e14b4b7ab9370.
- At the time of this state update, the Actions API had not yet returned a workflow run associated with this exact commit. The new tests are therefore NOT validated by CI yet. Do not infer a pass from the preceding green baseline.
- Crash semantics remain deliberately conservative: stale lock or ambiguous post-crash state means preserve the run, do not delete/repair event or lock files, and escalate for manual review; use a new run if safe recovery cannot be independently established.
- No production custody guarantee, distributed lock, network-filesystem guarantee, real candidate, real corpus, threshold qualification, or Final Held-out access.


### Exact-head concurrency/crash test validation

- Test code HEAD d8efd43d699a3c71d48978c9814e14b4b7ab9370 passed Push CI #47655877610; Python and Node jobs both SUCCESS.
- The new process-level concurrent-unseal test, stale-lock crash-state test, and post-unseal retry test are included in the Python mandatory witness-gate test step, which completed SUCCESS.
- This is validation of deterministic tests on the GitHub Actions Linux runner, not proof against power loss, malicious privileged writers, distributed filesystems, or production custody threats.
- Documentation-only follow-up commits are not covered by the test-code exact-head run unless separately validated.


## SEG-11 P1 — lifecycle write durability primitives (exact-head CI PASS)

- Added explicit file fsync for append-only event writes and frozen-manifest writes; added directory fsync after creating the run directory, first event ledger, manifest, lock file, and removing the lock file.
- Ordering: frozen manifest file is flushed/fsynced, then its containing directory is fsynced, then RUN_FROZEN is appended and fsynced. Event append is flushed/fsynced before the operation returns.
- Added a focused test that observes both regular-file and directory descriptors being passed to fsync during run initialization, freeze, lock acquisition, and lock release.
- Code commits: 1ce1ab04a0502a06c5c5a6209df7000ab5944061 and dd9f56804045da9e3949ed7f96e0993ff04e4bb6; test commit: bfb4a68f848368885e456fde7a3f3cac138ea1b6.
- Exact-head Push CI #47656305531 at bfb4a68f848368885e456fde7a3f3cac138ea1b6: Python and Node jobs SUCCESS; lifecycle test step SUCCESS.
- Boundary: fsync requests durability from the OS/filesystem but cannot prove storage hardware honors flushes, protect against privileged tampering, or provide guarantees on arbitrary network filesystems. This remains a local-filesystem prototype; crash/power-loss fault injection is not performed.


## SEG-11 P1 — fsync failure fail-closed behavior (exact-head CI PASS)

- Added DurabilityError classification for file and directory fsync failures. A lifecycle operation that encounters a durability error now preserves its run lock instead of releasing it as if the operation completed normally.
- Directory-open failures for fsync are also classified as durability errors.
- Added fault-injection tests for failure while syncing the frozen manifest and while syncing the event ledger. Manifest-sync failure leaves the manifest artifact, no RUN_FROZEN event, and a retained lock. Event-sync failure may leave a readable appended event but retains the lock because durable commit is unconfirmed. Subsequent lifecycle operations are blocked.
- Exact-head code/test commit: 15eafd0f59f34e8d5622d7bbc523b0a7182d367b; Push CI #47656598513, Python and Node SUCCESS. The lifecycle test step completed SUCCESS.
- This is deterministic fsync-error injection, not physical power-loss testing. A stale lock remains an intentional manual-review boundary; no automatic repair or deletion.


## SEG-11 P1 — durable append-only intake (exact-head CI PASS)

- Intake now flushes and fsyncs exact raw submission bytes and the generated receipt before returning; it fsyncs the submission directory after both file entries are created, and fsyncs the store directory after creating the per-submission directory.
- If the store root itself is newly created, its parent directory is fsynced. The supported intake path runs under the shared lifecycle lock, so any DurabilityError preserves the run lock.
- Added tests for successful fsync coverage of raw submission, receipt, store directory, and submission directory; added a raw-submission fsync failure test proving partial evidence is preserved and the lifecycle lock blocks subsequent intake.
- Exact-head test commit d42d43f1945e1c3663cd56df723a23505bc2f620 passed Push CI #47656831180; Python and Node jobs SUCCESS. Intake test step and lifecycle/witness-gate steps SUCCESS.
- Limitation: this remains a local-filesystem prototype. Parent-directory creation chains beyond the configured store root, network filesystems, hardware cache guarantees, and actual power-loss recovery are not certified. Do not use the legacy no-run_dir Python API for a real pilot.


## SEG-11 P1 — audit archive and witness artifact durability (exact-head CI PASS)

- Audit ZIP export now uses exclusive-create mode instead of overwriting an existing archive. After ZIP close it fsyncs the archive file and containing directory. A failed fsync leaves the archive artifact in place; a retry must use a new output path.
- Signed witness receipt creation now fsyncs the receipt and detached signature files and fsyncs their containing directories. If a later step fails, already-created artifacts are preserved for manual review; no cleanup/overwrite is attempted.
- Added tests for exclusive archive output, archive/parent fsync calls, archive-fsync failure preservation, witness receipt/signature fsync calls, and signature-fsync failure preservation.
- Exact-head test commit 5ac53f50ee46c7a9e9d1bb72a714d90dc1f0e5ff passed Push CI #47657124196; Python and Node jobs SUCCESS. Audit-export, witness-receipt, lifecycle, intake, and witness-gate test steps SUCCESS.
- Boundary: local filesystem fsync behavior only; no hardware flush, WORM, remote witness storage, or physical power-loss assurance. Audit ZIP inventory remains unsigned; authenticity still depends on the detached signed witness receipt and independently retained public-key trust anchor.


## SEG-11 P1 — witness private-key permission enforcement (exact-head CI PASS)

- Witness receipt creation now rejects a private key whose filesystem mode grants any group or other permissions; the key must deny group/other access.
- Added a regression test that temporarily sets the test private key to mode 0644 and verifies rejection, then restores mode 0600.
- Exact-head test commit 38d6b7740d29201e526870a2408a382aba5acdf9 passed Push CI #47657262987; Python and Node jobs SUCCESS, including the witness receipt and mandatory witness-gate steps.
- This is a POSIX mode-bit check only. It does not verify key ownership, hardware protection, key provenance, revocation, or witness identity. Operators must still authenticate the public-key fingerprint out of band and keep private keys outside Git and candidate/intake hosts.


## SEG-11 P1 — mandatory independent witness-key pin (exact-head CI PASS)

- Closed a trust-chain gap: a valid signature from a supplied public key did not prove that the key was an authorized witness key.
- Added require_independently_pinned_fingerprint(). Mandatory witness receipt recording and strict evaluator unseal now require a lowercase SHA-256 DER public-key fingerprint obtained from an independently authenticated channel, and compare it to the supplied key.
- The unseal CLI now requires --expected-witness-public-key-sha256. The strict unseal API also repeats the pin check immediately before appending EVALUATOR_UNSEALED; the pin is not trusted merely because a previous local event recorded it.
- Tests: missing pin rejected; mismatched pin rejected before WITNESS_RECEIPT_VERIFIED; changing the pin between witness recording and final unseal rejected; process-level concurrency and stale-lock tests remain green.
- First attempt CI #47661456719 FAILED because the missing-pin test accidentally passed the fixture pin. Failure preserved. Corrected test commit c7e96cf96759f3f7a87aeaf0f5d7d09aa72b6a22 passed exact-head Push CI #47661532175; Python and Node jobs SUCCESS.
- Key rotation is currently an explicit operator procedure: authenticate/distribute the new fingerprint independently, use it for new runs, retain old keys for historical verification. There is no machine-enforced revocation registry, validity interval, HSM, or identity directory. Revocation must be communicated through the independent trust channel; a caller can still misuse a revoked key if they deliberately supply its old pin.
- No real witness identity, candidate, corpus, production custody, or Final Held-out access is claimed.



## SEG-11 P1 — externally anchored signed witness trust policy (initial isolated implementation)

- Added `experiments/segmentation11_p1_witness_trust_policy.py` as a standalone module. It does not yet change the mandatory witness gate or strict unseal path.
- Trust policy schema `NCA-SEG11-P1-WITNESS-TRUST-POLICY-01` contains exact fields: schema, generation, sequence, witnesses. Each witness entry binds a trimmed identity to one lowercase SHA-256 DER public-key fingerprint and status ACTIVE or REVOKED; duplicate identities/fingerprints and unsorted entries are rejected.
- Policy bytes must be canonical JSON with one trailing newline. The verifier checks the exact policy-byte SHA-256 against an independently supplied pin, verifies the trust-root RSA signature, checks the trust-root DER fingerprint against a separately supplied independent pin, and requires exact externally supplied generation and sequence.
- The external policy digest is the rollback barrier. A valid signature and a larger local generation are not sufficient by themselves. Callers must obtain the current root fingerprint, policy digest, generation, and sequence through an authenticated channel independent of the policy files.
- Added a separate `authorize_new_evaluator_release()`: only an identity + key fingerprint pair with ACTIVE status can authorize a new release. Historical receipt verification remains separate; a revoked key may still verify an old receipt but cannot authorize a new evaluator release.
- Added tests for successful verification, missing digest pin, policy-byte tampering, replayed older policy digest, generation/sequence mismatch, wrong root pin, signature length tampering, duplicate entries, revoked-key release denial, and unknown fields.
- CI workflow now runs `test_segmentation11_p1_witness_trust_policy.py`. Exact-head CI is pending; do not claim these tests pass until the workflow for the resulting exact HEAD completes.
- Not integrated yet: witness-record gate and strict unseal still use the prior independently pinned witness-key fingerprint parameter. No trust-policy CLI, policy issuance/rotation tool, authenticated policy distribution channel, root-key rotation/revocation protocol, or machine-enforced monotonic state store exists yet. The module is an isolated protocol primitive, not production trust infrastructure.
- No real witness identity, real corpus, human candidate, qualification threshold, SEG-10/SEG-06 modification, or Final Held-out access is claimed.



### Exact-head trust-policy test correction and validation

- First trust-policy workflow run #47662444159 failed in the newly added test module at import time: the test source contained a literal escaped newline between two statements. All preceding Python test steps passed; Node job passed. This was a test-source formatting defect, not a trust-policy assertion failure. The failed run is retained.
- Corrected the source line break and tightened the revocation test so a policy update increments sequence from 1 to 2. The verifier requires callers to pin the new exact policy digest and expected sequence for the updated policy.
- Corrected test commit: d4d389af2b3c32a404251f25351b7888cdfa02f7.
- Exact-head Push CI #47662512995: Python SUCCESS and Node SUCCESS. The new witness trust-policy test step completed SUCCESS, as did the existing lifecycle, audit-export, receipt, and mandatory witness-gate steps. Node golden vectors, independent offset verifier, and one-million-value ES6 number corpus also completed SUCCESS.
- Validation applies to the isolated policy primitive and test suite only. The trust policy is not yet wired into witness recording or strict evaluator unseal.



## SEG-11 P1 — Witness Trust Policy lifecycle integration (initial gated path)

- `record_witness_receipt()` now accepts the seven trust-policy inputs as an all-or-none group. When supplied, policy verification and ACTIVE identity+fingerprint authorization occur while the run lifecycle lock is held, before `WITNESS_RECEIPT_VERIFIED` is appended.
- The witness event now records the exact policy digest, trust-root fingerprint, generation, sequence, and authorization decision.
- Strict `unseal_for_evaluator()` re-verifies the policy from the caller-supplied files and independent pins under the lifecycle lock. It repeats ACTIVE authorization and requires the current policy evidence to match the evidence bound into the witness event. A policy changed to REVOKED after witness recording is rejected before `EVALUATOR_UNSEALED`.
- The `unseal` CLI now requires trust policy path, detached signature, trust-root public key, independently pinned root fingerprint, exact policy digest, generation, and sequence in addition to the witness-key fingerprint. This CLI path cannot run with only the prior witness-key pin.
- Added integration tests for ACTIVE record+unseal, REVOKED policy rejection at record, and revocation after record but before unseal. The latter verifies no evaluator-unsealed event is appended.
- Exact-head code commit: `3a5b50e9acaba07c20637029ae53b06829e31ba0`. Push CI #47663092843 completed SUCCESS: Python and Node jobs both SUCCESS; the full lifecycle, witness receipt, witness gate, and trust-policy test steps all passed.
- Compatibility boundary: the Python functions still allow callers to omit all trust-policy arguments for legacy/synthetic test compatibility. In that case they retain the earlier independently pinned witness-key-only behavior. The production `unseal` CLI is strict and requires all trust-policy inputs. The next hardening task is to remove this programmatic bypass by making the legacy path explicitly named and requiring policy inputs on the normal APIs, while updating legacy-only tests to call the explicit compatibility functions.
- This integration does not establish a real authenticated policy distribution service, monotonic remote state, root rotation ceremony, HSM custody, or independent witness organization. External pins remain caller-supplied out-of-band values.


## SEG-11 P1 — Mandatory Trust Policy API boundary

- Closed the Python API compatibility bypass. The normal `record_witness_receipt()` API now requires all seven independently anchored Trust Policy inputs as mandatory keyword-only arguments; omission fails at Python argument binding before any lifecycle mutation.
- The normal `unseal_for_evaluator()` API likewise requires all seven Trust Policy inputs. It re-verifies the signed policy and ACTIVE identity+key-fingerprint authorization while holding the lifecycle lock, then checks exact policy evidence against the previously recorded witness event before appending `EVALUATOR_UNSEALED`.
- Renamed the witness-key-only receipt path to `record_witness_receipt_legacy()` and the witness-key-only evaluator release path to `unseal_for_evaluator_witness_legacy()`. These are explicit synthetic/historical compatibility interfaces, not supported pilot entry points. The older unwitnessed historical lifecycle path remains separately named `unseal_for_evaluator_legacy()`.
- Migrated synthetic compatibility tests to the explicitly named legacy APIs. Trust-policy ACTIVE, REVOKED, and policy-change tests exercise only the formal APIs. Added regressions proving formal record/unseal calls cannot omit policy parameters.
- Reviewed the SEG-11 P1 lifecycle CLI: it continues to require all Trust Policy files and independent pins. The CLI calls the formal APIs. The lifecycle-only test module uses only the separately named unwitnessed historical compatibility function; it does not call the formal witnessed release API.
- Exact-head code/test commit: `63bbad25de864a09389ead0c57d5faeda30946a0`. Push CI run #47664895085 (run 261): Python SUCCESS and Node SUCCESS. The mandatory witness-gate step, including both new omission regressions and ACTIVE/REVOKED lifecycle tests, passed.
- Failed intermediate runs are retained as experimental evidence: #47664713531 exposed three test-routing mistakes after the first API split; #47664834889 exposed one incorrectly constructed omission regression. These were test migration defects, not hidden or discarded. Corrected test routing and reran the exact branch head successfully.
- Remaining limitation: explicitly named legacy Python functions remain callable by code that deliberately imports them. They are retained only for synthetic/historical reproducibility and must not be used for a real pilot. Python naming is not a security sandbox. A future pilot needs a separate operational boundary for evaluator credentials and policy distribution.
- No authenticated policy distribution service, monotonic remote state, root-key rotation ceremony, HSM custody, independent witness organization, real witness identity, real corpus, human candidate, qualification threshold, or Final Held-out access is claimed.


## SEG-11 P1 — Trust-policy mutation and rotation hardening

- `verify_trust_policy()` now re-reads the exact policy bytes, detached signature bytes, and trust-root public-key fingerprint after cryptographic verification. If any artifact changed during verification, it fails closed before returning an authorization-capable policy result.
- Added adversarial test that mutates the policy file immediately after successful detached-signature verification but before verifier completion; the final consistency check detects the mutation and rejects it.
- Added witness-key rotation test: after the signed policy advances sequence and replaces the identity's key fingerprint, the old identity/key pair is denied for new release while the new pair is accepted.
- Added trust-root rotation test: a policy signed by the replacement root is accepted only when the replacement root fingerprint is supplied through the independent pin; the previous root pin is rejected.
- Existing replay/rollback, digest pin, generation/sequence, root pin, signature tampering, duplicate identity/key, and revocation tests remain active.
- Code commit `cffbb9dbda4bb1357cb968f9dcb40a86646c5c00`; test commit `99940dc9f918568b49ee0ef70e23e85dc9b51702`. Exact-head Push CI #47665145697 (run 266): Python SUCCESS and Node SUCCESS; trust-policy suite ran 13 tests, all passed.
- Important boundary: the before/after artifact check detects mutation during the verification window but is not an atomic filesystem snapshot and cannot eliminate a privileged writer's race after the final read. It is not a distributed monotonic state service. External authenticated pins and operational policy custody remain necessary.


## SEG-11 P1 — Transactional monotonic policy checkpoint reference

- Added `experiments/segmentation11_p1_monotonic_policy_store.py`, a standard-library SQLite reference adapter for transactional compare-and-append of trust-policy checkpoints.
- Checkpoint chain binds schema, fixed trust-root fingerprint, generation, contiguous sequence, exact policy SHA-256, and previous checkpoint SHA-256. The database maintains both an append-only event table and a current-head row; each read recomputes the chain and cross-checks the head.
- Every read and advance requires the caller's independently pinned checkpoint digest. An advance uses `BEGIN IMMEDIATE`, checks the caller's expected sequence + policy digest + external checkpoint, and appends exactly one sequence. Concurrent updates from the same base state serialize: one wins and the other is rejected as stale.
- Added tests for initialization, required external pin, sequential advance, stale CAS, sequence gaps, ledger tampering, database rollback against a newer external pin, root/generation changes without rotation protocol, unverified input rejection, and two concurrent writers.
- Workflow now runs `test_segmentation11_p1_monotonic_policy_store.py`. Exact-head CI #47666720864 (run 272, commit `3afa144eb93e2d3b0d6dfc6eefdf73eff8582652`) completed Python SUCCESS and Node SUCCESS.
- Failed first integrated run #47666640554 is retained: the stale-CAS test reused the old external checkpoint and therefore correctly failed earlier as a rollback mismatch, rather than reaching the expected-state CAS branch. The test was corrected to use the latest externally pinned checkpoint while presenting stale sequence/policy expectations; rerun passed.
- Critical limitations: SQLite is only a local reference adapter, not the independent service or anchor. A privileged operator able to rewrite both database and the external pin can still roll back state. The expected checkpoint digest must live in an authenticated independent system and be updated only after a successful committed advance. A crash between DB commit and external pin publication causes fail-closed recovery, not automatic rollback. Root/generation rotation is intentionally rejected pending a separate dual-control transition protocol. The Python adapter accepts a verifier result object; production service must verify policy signatures itself rather than trust caller-supplied `ok: true` dictionaries.
- Not yet integrated into witness record/unseal; next step is a service boundary that holds a linearizable policy-head read/lease through the evaluator-release decision, then wiring that result into the formal APIs. No production-grade monotonic service is claimed.


## SEG-11 P1 — Monotonic store formal policy-verification boundary (in progress)

- [x] Public `initialize()` and `advance()` accept signed policy artifact paths and independent pins, and invoke `verify_trust_policy()` internally.
- [x] Caller-supplied `{"ok": true}` dictionaries are no longer accepted by the public store methods.
- [x] Synthetic state-machine tests are routed through explicitly private verified-fixture helpers.
- [x] Regression tests cover public API argument rejection and invalid signed artifacts.
- [x] Exact-head CI for the final implementation/test commit.
- [x] Hold a transactional policy-head lease through the full witness evaluator-release decision.
- [x] Integrate the monotonic checkpoint into formal witness record and evaluator unseal.
- [ ] Replace local SQLite with an independently authenticated monotonic service before any real pilot.

Implementation commits include store lease `02cc6c13359e97c0a88ebc380d3e598ede8e1f42`, lease tests `f7e0a0967bf505775c181ae1610f85d91b6ecdd5`, formal witness integration `409de266e64f1a75d74d955902b0d3898bd21581`, formal unseal integration `da11f3d4ec7f73ee248d7b536f6d4a2287809ceb`, and integration test commit `2b499161783906418ca4296e4f10d8a43b9f3b1f`. Push CI #47668826874 (run 290) passed Python and Node. A final regression commit `baf7d2508cddaa8678233ea4f74341e107e0ea14` explicitly verifies that both formal Witness record and Evaluator unseal APIs reject omission of the monotonic checkpoint database or independent checkpoint pin; exact-head Push CI #47669103520 (run 294) also passed Python and Node. The SQLite adapter remains a local reference implementation, not a production or remote monotonic service.



## SEG-11 P1 — monotonic policy-head lease and Witness / Evaluator integration (exact-head CI PASS)

- [x] Added \`MonotonicPolicyStore.head_lease(expected_checkpoint_sha256=...)\`: opens a SQLite \`BEGIN IMMEDIATE\` transaction, verifies the complete checkpoint ledger and independently pinned head, and yields an immutable snapshot.
- [x] The lease retains the SQLite writer reservation until the context exits. A cooperating \`advance()\` writer using the same database blocks until the lease completes; exceptions roll back and release the transaction.
- [x] Formal \`record_witness_receipt()\` now requires both the monotonic checkpoint database and an independently pinned checkpoint digest. It acquires locks in the fixed order Run lifecycle lock → Policy head lease, verifies the signed policy against the leased generation, sequence, policy digest, and trust-root fingerprint, and holds the lease through \`WITNESS_RECEIPT_VERIFIED\` append.
- [x] Formal \`unseal_for_evaluator()\` now requires the same checkpoint inputs. It verifies the current signed policy against the leased head, rechecks ACTIVE witness identity/key authorization and the recorded witness-event binding, then retains the lease through \`_unseal_after_freeze_locked()\` and the \`EVALUATOR_UNSEALED\` append.
- [x] Lifecycle CLI requires \`--policy-checkpoint-database\` and \`--expected-policy-checkpoint-sha256\`; the formal CLI path cannot silently fall back to policy-file-only authorization.
- [x] Added lease tests for immutable snapshots, writer exclusion, exception rollback, and stale external pins.
- [x] Added formal gate integration tests using real signed policy artifacts and the SQLite checkpoint API.
- [x] Added a race test that pauses the evaluator-unseal decision while a revocation advance attempts to run; the revocation writer remains blocked until the unseal decision and event append finish, then advances successfully.
- [x] Exact-head Push CI run #47668826874 (run 290), commit \`2b499161783906418ca4296e4f10d8a43b9f3b1f\`: Python SUCCESS and Node SUCCESS. Python steps for lifecycle, audit export, witness receipt, mandatory witness gate, trust policy, and monotonic checkpoint tests all SUCCESS. Node golden vectors, independent offset verifier, and the one-million-value ES6 number corpus all SUCCESS.
- Failed intermediate runs are retained: #47668615383 and #47668687087 exposed an incorrectly scoped lease insertion in the historical legacy unseal function; #47668734168 exposed an over-escaped newline in signed policy test fixtures. The implementation scope and fixture encoding were corrected, and the exact-head run above passed. These failures remain part of the research record.

Boundaries:
- This is still a local SQLite reference adapter. \`BEGIN IMMEDIATE\` excludes cooperating writers using the same SQLite database; it is not a distributed lease, remote linearizable service, or guarantee for arbitrary network filesystems.
- The external checkpoint digest and trust-root fingerprint must remain in an independently authenticated channel. Rewriting both the SQLite database and the external pin can still defeat rollback detection.
- The lease prevents a cooperating policy advance from interleaving with witness registration or evaluator release. It does not establish an independent witness organization, authenticated identity directory, HSM custody, dual-control root rotation, or production custody boundary.
- A crash after a committed policy advance but before external anchor publication remains fail-closed and requires manual reconciliation; no automatic rollback is claimed.
- Python legacy compatibility functions remain callable by deliberate import and are not a security sandbox. They are not supported pilot entry points.
- No real witness identity, real corpus, human candidate, qualification threshold, or Final Held-out access is claimed.

## SEG-11 P1 — signed external monotonic anchor client contract (protocol reference only)

- [x] Defined a transport-independent client protocol for signed external anchor HEAD reads and compare-and-swap updates.
- [x] Client independently pins anchor ID and RSA signing-key DER fingerprint; verifies exact canonical JSON bytes, detached signature, RSA signature length, schema, exact fields, revision/sequence, checkpoint digest, and response status.
- [x] HEAD reads require exact expected revision, policy sequence, and checkpoint digest, so a valid but replayed older signed response is rejected.
- [x] CAS binds expected revision/sequence/checkpoint, next sequence/checkpoint, and a 32-hex operation ID; signed COMMITTED and CONFLICT responses are distinguished.
- [x] Specified durable idempotency semantics for retry after uncertain network outcomes; same operation ID + same request must return the original receipt, while key reuse with different request fields must fail.
- [x] Added a test-only atomic fake service and tests for signed reads, pin mismatch, signed CAS, conflict, idempotent retry, operation-ID misuse, tampering, malformed envelopes, invalid transitions, and concurrent CAS one-winner behavior.
- [x] Added CI workflow step for external anchor protocol tests.
- [x] Documented bootstrap, authentication, HSM/key custody, backup/recovery, and failure semantics.
- [x] Exact-head Push CI #47670428008 (run 304), commit 262d5d3848986feee796f6331926daef31a154b2: Python SUCCESS and Node SUCCESS; all existing SEG-11 suites and new external anchor protocol tests passed.
- [x] Retained failed first protocol CI #47670283683: exposed a tuple-unpacking defect in the client CAS response path. Fixed by unpacking the transport's (envelope_bytes, signature_bytes) tuple before signature verification; exact-head run 304 passed.
- [ ] Implement a real independently administered remote anchor service and authenticated transport.
- [ ] Add atomic external release-decision append so policy revocation and evaluator unseal are linearly ordered at the same service-side transaction boundary.
- [ ] Integrate external anchor receipts into policy advancement and the actual evaluator-key release boundary.

Critical boundary: the new client and fake service do not constitute a deployed external anchor. A signed read followed by local unseal is still vulnerable to a remote revocation race. The service must atomically append a release-decision receipt conditioned on the exact current anchor revision/policy head; until that operation exists and is verified at the actual key-release boundary, no production external-anchor unseal is claimed.

## SEG-11 P1 — external atomic evaluator release-decision client contract (implementation added; CI pending)

- [x] Added `ExternalReleaseDecisionClient.append_release_decision()` and the transport protocol method.
- [x] Request binds exact expected anchor revision, policy sequence/checkpoint, run ID, frozen manifest digest, witness identity/key fingerprint, fixed evaluator-key release decision type, and operation ID.
- [x] Signed receipt verification checks independent anchor/signing-key pins, canonical bytes, detached RSA signature, exact fields, request binding, revision/sequence/checkpoint, and recomputed decision digest.
- [x] Test fake models authoritative active-witness matching and serializes release append/revocation using one in-process lock.
- [x] Added tests for revocation-before-decision denial, decision-before-revocation ordering, stale revision, current-head revoked-witness denial, idempotent retry, operation-ID misuse, receipt tampering, signed-but-incorrect decision-digest rejection, timeout-after-commit reconciliation with the same ID, and concurrent release/revocation ordering.
- [ ] Run exact-head CI and fix any failures.
- [ ] Implement independently administered remote service with durable append-only decisions, durable idempotency, authenticated writers, and authoritative signed-policy verification.
- [ ] Integrate the verified decision receipt into the frozen-run lifecycle and actual evaluator-key release boundary, including crash recovery.
- [ ] Define and test whether the remote service verifies witness receipt/archive evidence or only records identity and digest claims.

Critical limitation: this is a client contract and in-memory test model only. The client does not upload or verify witness receipt/archive bytes. The service must independently validate ACTIVE status from its authoritative signed policy state; it must not trust client-supplied status. No production remote linearizability or evaluator-key release security is claimed.


## NCA distributed knowledge / Cloud Node architecture (decision recorded; implementation pending)

- [x] Recorded provider-neutral distributed architecture in `docs/NCA_DISTRIBUTED_KNOWLEDGE_CLOUD_NODE_ARCHITECTURE.md`.
- [x] Explicitly rejected a local SQLite database as the authoritative NCA Anchor.
- [x] Separated source materials, learning artifacts, cognitive state, model artifacts and operational evidence.
- [x] Defined logical Local Worker, Knowledge Repository, Cloud Coordinator, Memory/Index and Agent Gateway roles.
- [x] Defined portable JSON export layout, content-addressed immutable objects, append-only decisions/events, idempotency records, snapshots and independent trust pins.
- [x] Defined cross-machine migration/recovery and bounded disposable local caches.
- [x] Clarified GitHub/Gitee are versioned repository, review, replication and backup channels—not live transaction coordinators.
- [ ] Specify versioned JSON schemas and exact canonical-byte rules; do not claim RFC 8785/JCS until implemented and conformance-tested.
- [ ] Implement portable export/import validation and content-addressed object references.
- [ ] Define and test coordinator/storage-adapter atomicity, consistency, crash recovery and multi-client concurrency.
- [ ] Select and verify a cloud provider only after its current documented capabilities satisfy the coordinator contract.
- [ ] Deploy a real remote coordinator and verify cross-machine recovery.
- [ ] Define and implement NCA Brain API integration with git-evo-agent.

Important: this is an architecture decision and documentation commit only. No cloud Anchor, distributed training cluster, remote transaction service or complete NCA Brain is claimed as deployed.


## NCA Knowledge Base and Archive (design baseline recorded; implementation pending)

- [x] Added `docs/NCA_KNOWLEDGE_BASE_AND_ARCHIVE_STANDARD.md`.
- [x] Separated the logical knowledge base, durable archive and rebuildable indexes/caches.
- [x] Defined explicit knowledge lifecycle states: RECEIVED, INGESTED, EXTRACTED, UNDER_REVIEW, ACCEPTED, DISPUTED, REJECTED, SUPERSEDED and RETRACTED.
- [x] Defined logical collections for sources, concepts, claims, relations, evidence, uncertainties, learning events, experiments, snapshots and model artifacts.
- [x] Specified minimum portable record envelopes and record-specific fields for SourceMaterialRef, Concept, Claim, Relation, EvidenceRef, Uncertainty, LearningEvent, Correction and KnowledgeSnapshot.
- [x] Defined archive tiers, access classification, privacy/retention controls, content-addressed source storage, provenance-aware retrieval, deduplication, correction history and growth controls.
- [x] Defined import/export validation and fail-closed cases for duplicate IDs, missing references, digest mismatch, unsupported schema, stale/forked snapshots and unauthorized private-data export.
- [ ] Implement strict versioned schemas and validators.
- [ ] Implement content-addressed object storage adapter and portable manifest verification.
- [ ] Implement append-only learning events and deterministic knowledge snapshot projection.
- [ ] Add adversarial archive/import/recovery tests.
- [ ] Implement provenance- and uncertainty-aware retrieval.
- [ ] Integrate the NCA learning loop with the knowledge archive.

This commit records the knowledge-base/archive design only. No production knowledge database, object archive, vector index, remote sync service or cross-machine recovery implementation is claimed.


### Knowledge record schema v1 — structural contract added

- [x] Added `schemas/knowledge/v1/knowledge-record.schema.json` using JSON Schema Draft 2020-12.
- [x] Added strict top-level envelope fields and payload structures for source, concept, claim, relation, evidence, uncertainty, learning_event, correction and snapshot records.
- [x] Clarified non-self-referential digest scope: SHA-256 covers the canonical UTF-8 record with `content_digest` omitted; signature coverage is a separate byte contract.
- [ ] Validate the schema with an independent Draft 2020-12 validator and add positive/negative fixtures.
- [ ] Implement canonical-byte serialization and digest verification; do not infer this capability from the schema alone.
- [ ] Implement cross-record reference, event-order, lifecycle and access-policy validators.

The schema is a first structural contract, not yet an executable archive implementation. Canonicalization, referential integrity, signatures, persistence and coordinator transactions remain unimplemented in this milestone.


### Knowledge record validator — first executable milestone

- [x] Added dependency-free `nca/knowledge_records.py` for strict envelope/payload validation, duplicate-key-safe JSON parsing, digest calculation and verification, and record sealing.
- [x] Added tests covering all nine record types plus unknown/missing fields, unsupported schema version, invalid digest, duplicate JSON keys, non-finite numbers, malformed references, duplicate labels, timestamp shape and digest tampering.
- [x] Defined provisional `NCA-CJSON-1` reference serialization: UTF-8, sorted object keys, compact separators, direct Unicode, no Unicode normalization, reject non-finite numbers; content digest omits its own field.
- [x] Added a pinned source-record digest fixture to detect accidental serializer drift.
- [ ] Run the exact committed test file and full repository test suite on this branch/commit in CI.
- [ ] Add cross-language canonicalization conformance vectors; current Python profile is not yet approved for cross-language signatures or trusted distributed identifiers.
- [ ] Add whole-archive validators for duplicate IDs, dangling references, cycles, event continuity, privacy policy and retention.

Local isolated test result: 21 tests passed against the working-copy implementation. This is not GitHub CI evidence and does not establish full JSON Schema Draft 2020-12 conformance or production archive behavior.


### Knowledge Base schema/validator CI evidence (exact commit)

- [x] Expanded the Draft 2020-12 schema so all optional fields accepted by the Python validator are represented, with strict payload/locator field sets and unique-array constraints.
- [x] Added `tests/test_knowledge_schema.py` using `jsonschema==4.25.1`; schema self-check and six tests passed.
- [x] Added both knowledge test suites to the existing GitHub Actions Python job.
- [x] Exact commit `7e1388bc072e8e3946a4613637afb10d707ccd70`, Push Run #47743827556 / workflow run #336: `test_knowledge_records.py` passed 20 tests; `test_knowledge_schema.py` passed 6 tests.
- [x] In the same run, Node reference job passed; SEG-11 Python tests through monotonic-policy checkpoint passed.
- [ ] Full workflow is not green: the final existing SEG-11 external monotonic anchor test failed in `test_concurrent_revocation_and_release_have_one_linearized_order` with `AttributeError: 'FakeAnchorService' object has no attribute 'decision_log'`. This is separate from the knowledge-base tests and remains preserved for follow-up.
- [ ] Re-run the exact latest code head after any further validator/schema changes.

The first CI attempt (#335) also exposed an indentation defect in the validator; that defect was corrected before #336. Keep both runs as development history. Do not report the whole workflow as passed.


### Knowledge archive adapter — local reference implementation

- [x] Added `nca/knowledge_archive.py`: immutable SHA-256 object storage and immutable record blobs.
- [x] Added deterministic ZIP export with a canonical manifest, fixed timestamps, sorted members and ZIP_STORED entries.
- [x] Added fail-closed archive verification for duplicate entries, unsafe paths, symlinks, unexpected members, record/object digests, duplicate record IDs and source object/length binding.
- [x] Added verified restore into a second local archive root to exercise cross-machine portability semantics.
- [x] Denied plaintext export for PRIVATE and RESTRICTED records; encrypted export remains unimplemented.
- [x] Added 11 archive tests; exact CI run #340 passed all 11.
- [x] Exact CI run #340 also passed 20 knowledge-record tests and 6 JSON Schema Draft 2020-12 tests.
- [ ] Add signed export manifests with independently provisioned trust pins.
- [ ] Add whole-archive cross-record reference, duplicate-ID, event-chain and lifecycle validators.
- [ ] Add retention/deletion policy enforcement, encryption and tenant-aware authorization.
- [ ] Replace local reference adapter with a remote object-store adapter plus a transactional coordinator; no production remote storage is claimed.

Exact tested code commit: `1b97fb296a69ecb6bd5bb336dfd5fbea92540a51`. Workflow #340 is overall red because of the separate SEG-11 `FakeAnchorService.decision_log` failure; all three knowledge-base test steps passed. Local filesystem storage remains a disposable adapter, not an authoritative Anchor.


### Archive object-set binding hardening

- [x] Export now rejects unreferenced objects and requires every exported object to be referenced by an included source record.
- [x] Verifier independently checks exact object-set binding and source byte-length equality.
- [x] Added orphan-object regression test; exact Push Run #47744995430 passed 12/12 archive tests.
- [x] Same run passed 20/20 record tests and 6/6 schema tests.
- [ ] Whole-archive cross-record reference resolution and append-only learning-event continuity remain next.
- [ ] Full workflow remains red on the unrelated SEG-11 FakeAnchorService `decision_log` AttributeError; knowledge-base test steps are green.


### Closed archive reference validation

- [x] Added whole-record-set validation for duplicate IDs, dangling references, type mismatch, optional digest-pin mismatch and provenance-parent cycles.
- [x] Export builder and ZIP verifier both run the same closed-set validator.
- [x] Archive is explicitly closed: all record references must resolve inside the export; external references require a future explicit manifest declaration.
- [x] Added five reference-integrity tests; exact Push Run #47745377883 passed archive suite 17/17, record suite 20/20 and schema suite 6/6.
- [ ] Add append-only learning-event sequence/head validation and deterministic snapshot projection.
- [ ] Add lifecycle transition authorization and explicit external-reference manifest support.
- [ ] Full combined workflow remains red only at the separate SEG-11 external monotonic anchor test failure.

## SEG-11 P1 — external atomic release decision integrated at lifecycle unseal boundary

- Added receipt/signature SHA-256 fields to \`ReleaseDecisionReceipt\`, allowing the local lifecycle event to bind the exact signed external response without treating the digest as a substitute for the remote signature.
- Added \`unseal_for_evaluator_with_external_anchor()\`. It retains the run lifecycle lock and local monotonic policy-head lease, re-verifies the frozen manifest/submissions/intake receipts, witness archive and receipt, independently pinned witness key, signed trust policy, and local checkpoint. Only after these local checks pass does it request the external atomic release decision; it appends \`EVALUATOR_UNSEALED\` only after the signed external receipt is verified.
- The local unseal event records the external anchor ID/revision, policy sequence/checkpoint, run and manifest binding, witness identity/key fingerprint, operation ID, decision digest, and exact receipt/signature digests.
- Added integration tests for successful decision binding, revocation-first denial, local frozen-input mutation preventing a remote request, and timeout-after-remote-commit recovery using the same operation ID. These tests passed in SEGMENTATION-11 JCS workflow run \`50613818014\` on code commit \`c2750db8490d10e18a0907facb1576d235658453\`.
- The supported lifecycle CLI now requires an authenticated transport factory, independently pinned anchor signing key and anchor ID, expected anchor revision, and operation ID. It recognizes an existing \`WITNESS_RECEIPT_VERIFIED\` event so an uncertain remote timeout can be retried without attempting to record the witness receipt twice.
- Protocol documentation updated in \`docs/SEG11_P1_EXTERNAL_MONOTONIC_ANCHOR_PROTOCOL.md\`.
- Exact code commit \`c2750db8490d10e18a0907facb1576d235658453\`: SEGMENTATION-11 JCS workflow \`50613818014\` SUCCESS; NCA full CI \`50613818018\` was still running at handoff. Documentation-updated HEAD is \`274abf8fa4cd16bd4a5ad282dfbb35f56e42147b\`; exact-head JCS workflow \`50613867178\` and NCA full CI \`50613867173\` were still running.
- Remaining boundary: no independent remote anchor service or authenticated transport is deployed; service-side durable idempotency, authoritative policy verification, writer authentication, backup/recovery, and signing-key custody remain unimplemented. The lifecycle appends an externally authorized unseal event, but the answer key remains in out-of-band evaluator-controlled storage; physical key release is not implemented or claimed. The older \`unseal_for_evaluator()\` remains a local-checkpoint reference API for historical tests and is not the externally anchored CLI path.


## SEG-11 P2 — durable reference anchor service prototype

- Added `experiments/segmentation11_p2_durable_anchor_reference.py`: test-only POSIX filesystem reference model with cross-process advisory locking, fsync + atomic state replacement, persisted operation request digests and exact signed receipts, and serialized revocation/release ordering.
- Added `experiments/test_segmentation11_p2_durable_anchor_reference.py`: restart/idempotency, operation-ID misuse, persisted conflict, revoke-first, release-first, and two-process CAS race tests.
- Added the P2 focused test to the SEGMENTATION-11 JCS workflow.
- This model is deliberately single-host and non-production. It does not establish independent custody, network authentication, signed authoritative policy verification, disaster recovery, consensus, HSM custody, or physical evaluator-key release. No service deployment or production key provisioning was performed.
- Exact-head CI result is pending.

## SEG-11 P2 — root-signed witness policy enforcement

- Extended the durable reference service to require a configured policy-root public key and independent fingerprint pin for signed witness-policy operations.
- The service reuses the P1 canonical signed-policy verifier, persists exact policy bytes/signature, re-verifies the bundle on state load, and checks that the active-witness projection exactly matches signed ACTIVE entries.
- Policy sequence must advance contiguously; generation cannot roll back or jump by more than one. The root-key fingerprint is rechecked at the serialized commit boundary.
- Unsigned direct witness mutation is rejected. Signed policy installation and release decisions share the same cross-process transaction lock.
- Expanded tests cover signed revocation, invalid signatures, policy replay/skip, root pin mismatch, restart verification, and existing release/revocation ordering and multiprocess CAS behavior.
- CI for this updated exact HEAD is pending. Scope remains a single-host experimental reference service, not a production external trust anchor.


## SEG-11 P2 — service-side signed-policy verification and strict request boundary (CI pending)

- Exact implementation branch HEAD: `0e0880a82e6bd6933b578779b16a38460dda1fc1`.
- The durable reference service no longer permits direct unsigned witness activation/revocation. It requires a configured policy-root public key and an independently pinned SHA-256 fingerprint.
- It reuses the existing P1 signed trust-policy verifier; persists the exact policy bytes and signature; re-verifies the persisted bundle on state load; and rejects an active-witness projection that differs from the verified ACTIVE entries.
- Policy sequence must advance exactly once; generation cannot roll back or jump by more than one. Root-key fingerprint is rechecked immediately before the serialized policy commit.
- The release endpoint now validates exact request fields, positive integer versions, lowercase digest syntax, bounded trimmed IDs, and the sole supported decision type before touching state.
- Added tests for invalid policy signatures, persisted signature tampering, sequence replay/skip, generation jump, root-pin mismatch, unsigned mutation rejection, malformed release requests, revocation ordering, restart recovery, and two-process CAS.
- The exact-head SEGMENTATION-11 JCS and NCA CI runs for `0e0880a82e6bd6933b578779b16a38460dda1fc1` have not yet been returned by the workflow-run lookup. Earlier P2 tests passed on the preceding commit, but they do not validate this expanded final test set. Do not claim the current HEAD passed until its own runs complete.
- Scope remains a single-host experimental reference service; no remote deployment, authenticated writer transport, independent trust-root custody, HSM/KMS, consensus, HA, or disaster-recovery implementation is claimed.


### SEG-11 P2 test-fixture amendment

- Follow-up exact code/test HEAD: `d81f9ca79907d82a91159ff74a7a16909778baf8`.
- Corrected the generation-jump test fixture to append one actual LF byte to the canonical policy JSON (rather than the two literal characters backslash+n).
- This is a test-fixture correction only; service implementation semantics are unchanged.
- Exact-head Push CI lookup has not yet returned a run for this commit. Earlier CI on `0e0880a82e6bd6933b578779b16a38460dda1fc1` was queued at the last check and does not validate this corrected fixture.


### SEG11-P2-POLICY-01 — initial CI failure retained; fixture corrections pending validation

- Permanent experiment record: `experiments/SEG11-P2-POLICY-01/README.md`.
- Initial exact-head JCS run `50641433428` failed two P2 tests. Both were test-fixture defects: one encoded a literal backslash+n instead of LF; another omitted the required `decision_type` when directly invoking the service.
- Corrections: `66fd0c0c2e49a59c06c2fc66c21c5f26275cb6d1` and `0a003675e56705dac02b0f41b163af4e59a3ac87`.
- The branch now includes the permanent failure record at `64d660e102a9d442ed44432d15c1bf78ab9f855c`. Corrected exact-head CI remains pending; the earlier failed run is not erased.


### SEG11-P2-POLICY-01 — corrected exact-head focused validation

- Corrected code/test HEAD: `0a003675e56705dac02b0f41b163af4e59a3ac87`.
- SEGMENTATION-11 JCS Push run `50641550603` completed successfully; both `python-reference` and `node-reference` jobs passed. The P2 durable service test step completed `success`.
- NCA full CI run `50641550634` was still in progress when this amendment was recorded. Do not mark full NCA CI passed until it completes.
- The earlier failed run `50641433428` remains retained in the experiment archive; it is not erased by the corrected run.
- Latest documentation/archive amendments follow the validated code/test HEAD; they do not alter implementation or test code.
