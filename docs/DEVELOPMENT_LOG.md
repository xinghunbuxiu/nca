## 2026-12-02 — NCA-2.0v protocol decomposition

### Question
Do the existing cryptographic and retention layers reveal real-world independence, or do they only authenticate statements and retained views?

### Existing evidence reviewed
- NCA-2.0r already includes distinct declared roots with evaluator-only spoofed actor identity.
- NCA-2.0s already includes identical observable declarations with different hidden actor/label realities and requires identical fusion output.
- NCA-1.5i–1.5n implement signed lineage, dual-signed collection events, persistent ledger/checkpoints, checkpoint gossip, receipt-head anchoring, and a finite trust root. Their documented guarantees explicitly do not prove observation truth, real identity, or independence.

### Decomposition and decision
The next smallest experiment is cross-layer observational indistinguishability, not another channel. Construct one valid signed evidence package and evaluate it against two hidden governance/dependency worlds while keeping every verifier-visible byte identical. Reuse existing verifier APIs; do not alter production logic.

### Protocol artifacts
- Added bilingual NCA-2.0v protocol docs.
- Added README index and state/memory handoff.
- Created branch research/nca-2-0v-cross-layer-observational-indistinguishability from validated NCA-2.0u HEAD 48e6f7f978cb94063b553c8020022048668eeeff.
- No evaluator or tests have been implemented yet; no result is claimed.

### Limits
The paired worlds are synthetic hidden metadata. This can demonstrate an information boundary in the protocol model, not prove facts about a real deployment. Protocol acceptance must not be conflated with independence verification.

### Learning-story seed
Two libraries can show identical notebooks, signatures, and receipts even if one set was collected by different people and the other was coordinated by one controller. If the visible records are identical, the honest answer is that the records validate but independence is not proven.

### Next
Build the deterministic end-to-end evidence fixture, run all existing verification layers, compare byte-level inputs and normalized outputs, then add tampering controls and focused CI tests.


## 2026-12-02 — NCA-2.0v evaluator and cross-layer controls implemented

- Built one deterministic Ed25519 evidence package spanning signed lineage (including a COPY parent edge), collector/witness event signatures, ledger/checkpoint, two retainer receipts, receipt-head attestations, and finite-root witness-log anchoring.
- Split the verifier-visible VerifierPackage from evaluator-only hidden world maps. The verifier functions receive only the public registry and signed evidence records; hidden actor/key-controller and upstream-feed relationships are kept outside the verifier input.
- Compared canonical verifier-input bytes and normalized verifier reports under independent-control and shared-control hidden worlds. The evaluator records input/output invariance, protocol validation coverage, independence-unproven rate, and false independence assertions separately.
- Added focused negative controls for altered signed parent edges, wrong source/key binding, tampered collection events, duplicate event replay, altered receipts, wrong pinned root, and mismatched retained root-head copy.
- Added the NCA-2.0v test/evaluator and CI artifact upload; added v to push branch filters and u as the base branch for the next PR.
- No production modules changed.

### Validation status and preserved failure

- An intermediate run on an earlier test-fixture commit failed because tests passed the EvaluationFixture wrapper where a VerifierPackage was expected. The failure was in the test harness wiring, not in a production verifier.
- Corrected tests to pass fixture.verifier_input and moved hidden-world maps to a separate evaluator-only object. Further assertions derive byte-identical input/output metrics and keep observation/truth/rollback flags false.
- Final documentation-updated HEAD ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa passed Push CI #46879022490 and PR CI #46879031874 (77/77 steps each; 363 full tests and 10 focused tests each). Push artifact #15602258352 and PR artifact #15601599770 were downloaded and parsed; embedded JSON SHA-256 matched exactly: 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf. All 10 evaluator assertions passed.

### Next
NCA-2.0v exact-head validation is closed. Next: analyze active acquisition/challenge protocols and design a bounded experiment without changing production fusion/learning or adding another vote channel. Keep PR #36 and PR #34 open until explicit merge approval.


## 2026-12-02 — NCA-2.0v exact documentation HEAD closed

- Final HEAD ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa passed Push CI #46879022490 and PR CI #46879031874; both completed 77/77 steps, 363 full tests, and 10 focused NCA-2.0v tests.
- Downloaded and parsed Push artifact #15602258352 and PR artifact #15601599770. Both contain the same 5,460-byte result JSON with SHA-256 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf.
- All 10 assertions passed. Byte-identical input and output invariance 100%; protocol validation coverage 100%; independence verification coverage 0%; all 6/6 independence flags unproven; false-independence assertions 0.
- PR #36 and PR #34 remain open/unmerged. No merge performed.

### Next research question
Can a verifier-initiated acquisition challenge add genuinely new observable evidence about acquisition independence, and where must the system still return UNKNOWN under shared-controller/adaptive adversaries? Design an experiment with explicit threat tiers and byte-level observability controls before implementing anything. Do not add a third vote channel or modify production fusion/learning.


## 2026-12-02 — NCA-2.0w acquisition challenge design opened

- Inspected nca/witness.py, signed_lineage.py and ledger.py. Existing witness nonce is part of a signed event and replay detection is scoped to the supplied batch; it is not a verifier-issued nonce with durable cross-session consumption.
- Inspected nca/revision.py, facts.py, inference.py and concepts.py. Current learning-related components include bounded incremental rule revision, template-based Chinese fact memory, two explicit inference rules, and numeric unlabeled concept clustering. They are not yet integrated into one cognitive loop.
- Opened bilingual evaluator-only protocol design: compare M0 current witness baseline, M1 verifier-issued challenge binding with persistent consumption, M2 commit-before-reveal, optional M3 attestation metadata.
- Threat model covers honest independent collectors, shared upstream, one controller/multiple keys, adaptive replay/copy, collusion, operational failures, and trust-root compromise.
- Paired worlds reuse byte-identical visible transcripts under evaluator-only hidden ownership/dependency maps. Preserve UNKNOWN; no third vote channel; no production module changes.
- Child-learning story seed records the difference between fresh task cards and proof of independent work.
- Design only; no evaluator, implementation, or results claimed.


## 2026-12-02 — NCA-2.0x first integrated cognition cycle

- Added a bounded integration of explicit sentence parsing, evidence-backed facts, IS_A transitivity, inherited REQUIRES, conflict/UNKNOWN, append-only event sequence, and snapshot/restore.
- Added child-science seed and synthetic counterexample scenario; no claims of unrestricted language learning or general intelligence.
- Added focused tests and deterministic evaluator; CI validation pending.


## 2026-12-02 — NCA-2.0x exact-head validation closed; NCA-2.0y opened

### NCA-2.0x validation

- Exact HEAD cf5f3f983a560d8278e760817329a9d033fb5f5f passed Push CI #46887919483 and PR CI #46887929861; Push completed 78 steps and PR completed 81 steps, both successful.
- Both workflow cognitive-cycle artifacts were downloaded. Their embedded JSON files were 4,196 bytes and byte-identical; SHA-256 ee8050f771062de19453ad56fc486c26292c112fc321aff2b91d8c975f5eb525.
- Seven evaluator assertions passed: four facts learned, transitive inference, inherited requirement, unsupported claim remains UNKNOWN, counterexample yields CONFLICT, restart preserves knowledge, and event sequence is contiguous.

### NCA-2.0y experiment

- Opened branch research/nca-2-0y-heldout-composition-provenance from the validated NCA-2.0x HEAD.
- Added a held-out botany fixture (fern → moss → plant → living thing; plant requires water) to test two-hop composition using only the existing IS_A transitivity and IS_A-inherits-REQUIRES rules.
- Added tests that derived proofs preserve every evidence sentence and source label, identical propositions from two declared sources remain separate records, provenance survives snapshot/restore, and missing links remain UNKNOWN.
- Added bilingual protocol docs and CI evaluation/artifact steps. No production inference or learner logic changed.
- Current implementation head da612726ff22d1270cc5a186212e69dd5133afad; CI pending. No result is claimed until both workflow runs and artifacts are checked.

### Learning-story seed

A researcher swaps the familiar tree for a fern and divides the classification path into two steps. The system can connect the new entity names through explicit evidence while retaining each source card. When the animal link is absent, it says UNKNOWN. This is a real test scenario, not a claim that the system has learned biological taxonomy generally.


## 2026-12-02 — NCA-2.0z append-only evidence lifecycle prototype opened

- NCA-2.0y exact head c0270327253ad3a13a6e9b994d646be5142957a3 passed both Push CI #46889395927 and PR CI #46889468258. Its evaluator JSON artifacts were downloaded, parsed, and found byte-identical (3,427 bytes; SHA-256 0b59d461addd93e463de076ead772dab273d05d957750f46608868025c5a5318); all six assertions passed.
- Code audit found the cognitive loop can accumulate counter-evidence and report conflict, but has no explicit evidence lifecycle for withdrawal/correction while preserving an immutable historical trail.
- Opened research/nca-2-0z-evidence-lifecycle-revision from the NCA-2.0y head.
- Added an isolated evidence lifecycle prototype, seven focused tests, six evaluator assertions, bilingual semantics docs, and CI wiring. The prototype does not modify production cognition, inference, fusion, or learner modules.
- Validation is pending. No success claim until both workflow runs and result artifacts are checked.
- Design guardrail: an explicit correction records source and reason; it is not autonomous truth discovery. Retracting one evidence ID must not erase another source's record. Failed correction must be atomic. Historical evidence remains inspectable; inference uses only ACTIVE evidence.
- Child-friendly story seed records a real software behavior: correction marks the old note superseded and links the replacement rather than silently erasing history.


## 2026-12-02 — NCA-2.0z adversarial validation and exact-head CI

- The first full adversarial run exposed a test expectation mismatch: inference can emit multiple valid proof paths from one remaining source. The test now checks the set of sources across all proof facts rather than assuming one proof path. This was a test assumption failure, not a production inference defect.
- Subsequent tampered-snapshot tests failed because the fixture changed one correction-event field while leaving linked event/record fields inconsistent. Preserved failures included mismatched replacement ID, source, and statement; these did not isolate the intended backward-supersession condition.
- Final repair added an invariant to `EvidenceLifecycle._validate`: a SUPERSEDED record must point to an existing later record (`target_index > source_index`). Missing, self, and backward links are rejected.
- Exact HEAD `30c2afb86a2ad8b8337cd3a8b3ffdfb297e4978d` passed Push CI #46903861838 and PR CI #46903878943.
- Downloaded Push artifact #15617941355 and PR artifact #15616194513. Both contain `nca_2_0z_evidence_lifecycle.json`; embedded 1,014-byte JSON files are byte-identical, SHA-256 `fc5198dcaf76e76e6e96e50642532e53d4bcd79002548aaa7f43b91c0a2e5608`.
- All six evaluator assertions passed: scoped retraction, inactive evidence exclusion, correction history, atomic failed correction, full-history restore, and unsupported-claim rejection. Metrics: 4 records, 2 active, 2 closed, 5 events.
- Scope remains isolated: production CognitiveCycle, FactMemory, InferenceEngine, fusion, and learners were not modified. This does not establish autonomous truth discovery or durable tamper-proof storage.

### Next adversarial work
- Harden rejected-observation event validation: bind rejected text/status/reason to parser output and reject inconsistent fields.
- Validate exact event schemas and record/fact types; test duplicate, reordered, omitted, and extra-field events.
- Exercise longer correction chains, retraction after correction, and restore after each lifecycle transition.
- Keep PR #41 open until the next adversarial pass and user approval; do not merge automatically.
## 2026-12-02 — permanent experiment archive standard adopted

- Established docs/EXPERIMENT_ARCHIVE_STANDARD.md: every NCA experiment is retained regardless of outcome, including failed, negative, inconclusive, superseded, and invalidated experiments.
- Required records include hypothesis, exact commit, inputs/method, raw outputs, failure classification, final disposition, reproduction instructions, CI run IDs, artifact hashes, limitations, and links to follow-up experiments.
- Historical results must not be overwritten. Corrections are dated amendments; invalid test fixtures remain recorded and are classified as invalid tests rather than silently discarded.
- This standard explicitly separates implementation defects, experiment-design defects, test-oracle/fixture defects, infrastructure failures, and scientific/hypothesis failures.
- NCA-2.0z strict-event-validation commit f7e539239fbb22387a26bcedd3a99b311afa861f passed Push CI #46905629023 and PR CI #46905642558.
- Push artifact #15618292300 and PR artifact #15619056176 contain byte-identical 1,014-byte evaluator JSON; SHA-256 fc5198dcaf76e76e6e96e50642532e53d4bcd79002548aaa7f43b91c0a2e5608. All six evaluator assertions passed.
- The four new tests specifically reject tampered rejected-observation status/reason and unexpected event fields. Passing evaluator metrics are unchanged; this is a validation-hardening step, not a new cognition capability.
## 2026-12-02 — NCA-2.0z-EVENT-ORDER-01: event chronology defect discovered

- Added permanent experiment record at experiments/NCA-2.0z-EVENT-ORDER-01/README.md.
- PR CI #46912191184 for test commit b929f85d39c284718147cb77f7ef114e6e85f3a1 failed: 417 tests run, 1 failure. The failing test `test_restore_rejects_observation_events_out_of_evidence_id_order` expected ValueError but restore accepted two valid observation events whose payloads had been swapped while sequence numbers remained 1 and 2.
- Classification: genuine implementation defect. The prior validator checked contiguous event sequence but did not check monotonically increasing evidence introduction IDs.
- Corrected in commit 47d65632f64e9082d82bc5ecc8908d68b404e2b8: enforce next sequential evidence ID on OBSERVED/CORRECTED introductions, replay active IDs through corrections/retractions, and reject non-string event type safely.
- Corrected commit Push CI #46912456808 and PR CI #46912470708 were pending at documentation time. Preserve the failure as an immutable historical result; do not relabel it as a successful test.
## 2026-12-02 — NCA-2.0z-EVENT-HISTORY-02

- Added permanent experiment record: `experiments/NCA-2.0z-EVENT-HISTORY-02/README.md`.
- Added tests for duplicated OBSERVED event, duplicated RETRACTED event, missing observation introduction, and deletion of a rejected-only event.
- The rejected-only deletion test is an intentional characterization of a known limitation: restore accepts a truncated history when the deleted event created no evidence record. The snapshot has no external integrity anchor, so internal consistency checks cannot establish completeness.
- Test commit: `33d2f63d5a9fe94ac3d5527386f1b66b82ec5937`. CI verification must be tied to this exact SHA before marking the experiment complete.


### 2026-12-02 — EVENT-HISTORY-02 CI failure and correction

- Exact failing test commit `33d2f63d5a9fe94ac3d5527386f1b66b82ec5937`: Push CI #46913644614 and PR CI #46913660414 both failed after 421 tests with one failure, `test_restore_rejects_duplicate_observation_event`.
- The validator rejected the duplicated event, but reported creation-order violation before detecting that the evidence ID had already been introduced. Subsequent heads `418afa20b4a720089836a69878fe1c732e9ab4dc` and `8a3cd4a201ba3a64a2f4e8683ad84858ea066877` retained the same failure (runs #46913713384/#46913732233 and #46913771461).
- Classification: validation-order / diagnostic precedence defect, not acceptance of a duplicate event.
- Corrective commit `13928c6d9620cd6dbf9a356798becb03c0039a9f` moves duplicate-introduction detection ahead of sequential creation-order validation. Permanent dated amendment is recorded in `experiments/NCA-2.0z-EVENT-HISTORY-02/README.md`.
- CI for the corrective commit is pending; do not declare EVENT-HISTORY-02 passed until exact-SHA Push and PR workflows both pass.


### 2026-12-03 — NCA-2.0z-EVENT-ANCHOR-03 signed event ledger integration

- Added `nca/evidence_lifecycle_ledger.py`, an adapter that reuses the existing Ed25519 envelope/hash-chain and external checkpoint implementation. Each lifecycle event, including rejected-only observations, becomes a signed ledger entry.
- Added five tests for rejected-event omission detection, checkpoint requirement, idempotent prefix append, divergent history refusal, and checkpointed ledger truncation.
- Preserved initial test failure: Push CI #47013629945 for `d61ab8e954a27a2c41c2c25c29ef344e0ec66759` ran 426 tests and failed one test because the truncation fixture wrote a literal `\\n` instead of an actual newline. Corrected in `fa4c433648a0098ae3d27712040f7344e8975029`.
- Verifier correction `9ea8de0b4f0260ed3531bdaf47eeab82a4736b85` ensures checkpoint failures such as `CHECKPOINT_MISMATCH` are not masked by event comparison status.
- Archive: `experiments/NCA-2.0z-EVENT-ANCHOR-03/README.md`. Exact corrected-head Push/PR CI is pending; no success claim yet.


### 2026-12-03 — EVENT-ANCHOR-03 exact-head verification

- Added the sixth test for a signed event tail newer than the latest external checkpoint. The expected status is `UNANCHORED_TAIL`; event equality can be true while `fully_anchored` remains false.
- Exact code/test HEAD `d054d182e22ba336914e3c816597c3081f8fa95b`: Push #47013929645 and PR #47013935824 both passed.
- Exact archive HEAD `6c0e21da1f91271978b5f18beb0bca557958afbf`: Push #47013944974 and PR #47013954189 both passed.
- The original fixture failure remains preserved; corrected CI does not overwrite its historical result.
- Bounded result: signed lifecycle-event consistency and checkpoint state are validated in the current test model. Source truth, unique human identity, genuinely independent checkpoint custody, and compromise resistance across both storage domains remain unproven.


## 2026-12-03 — NCA-2.0z signed lifecycle append hardening

- Review of the signed lifecycle adapter found two append-path gaps: a mutated in-memory lifecycle could be passed to the signer, and the idempotent zero-append path did not re-check the existing envelope signature chain.
- Added restore/validation of the lifecycle snapshot before signing. Invalid in-memory history now raises `LedgerError` and is not written.
- Added signature-chain verification before prefix comparison, including the idempotent path.
- Added two regression tests: invalid in-memory event sequence is rejected before file creation; tampered existing signature is rejected even when no new event is needed.
- Exact code/test HEAD `66937fade02fcce21e651fd9310b4d2e1838942a` passed Push CI #47014925061 and PR CI #47014930718.
- Lifecycle-ledger focused tests now total eight. Prior failures remain preserved in the experiment archive.
- Scope remains the evidence lifecycle adapter only. No production cognitive cycle, inference, fusion, or learner modules changed.


## 2026-12-03 — NCA-2.0z-KEY-ROTATION-04 exact-head result

- Added permanent record: `experiments/NCA-2.0z-KEY-ROTATION-04/README.md`.
- Tested writer-key rotation for one source identity across both revocation and compromise cases: old key signs before the status-change date; replacement key signs afterward.
- Preserved initial test-oracle failure: commit `9ffd5c1b01e819e15259b026dac2c05683e28a84`, Push CI #47017802744, 431 tests with two failures. The test expected `REVOKED_AT` / `COMPROMISED_FROM`, but the verifier correctly returned `VALID_PRE_REVOCATION` / `VALID_PRE_COMPROMISE`. Classification: incorrect test expectation, not a verifier defect.
- Corrected expected statuses in commit `1d43b09045b28eae574582e3de146d3dbb14be56`.
- Exact corrected HEAD passed Push CI #47017813313 and PR CI #47017819878.
- Result: historical validity, current trust, and checkpoint anchoring are separate. Old signatures can remain historically valid while their key is not trusted now; the new key is active/trusted; the complete matching history can still be externally anchored.
- This validates bounded key-registry/ledger behavior only. It does not prove source truth, trusted time, secure key custody, unique identity, independent checkpoint custody, or distributed consensus.


## 2026-12-03 — NCA-2.0z key registry chronology: defect found and corrected, CI pending

- Adversarial test commit `3f8692f1e0b9b59eb2cd9c5a0e01e5aaf58c6d80` failed both Push CI #47023707890 and PR CI #47023714730 after 434 tests with three failures.
- Two failures were real metadata validation defects: key revocation and compromise dates earlier than `active_from` were accepted.
- One failure was a real trust-status precedence defect: revocation on 2026-06-01 followed by compromise on 2026-08-01 yielded `VALID_PRE_COMPROMISE`, hiding the earlier revocation cutoff.
- Archive commit `6e9d5219aae94b773c808e8ddc8e2fd15c8b6a10` reran the same failing suite (Push #47023726104, PR #47023732438); it did not reveal additional defects.
- Fix `d86b03ce13e8ec2dbab2bb3a08a9b603041dd29a`: reject status dates before activation; classify historical/current trust using the earliest trust-ending date.
- Expanded regression tests `61977943a4e1dcc06556c7bb566fe900b47349e1` cover signatures between cutoffs and the inverse ordering.
- Exact corrected-head CI pending. Do not close the experiment until Push and PR CI both pass.



## 2026-12-03 — same-day key trust termination ambiguity

- Probe commit `eb33dd3ea44d48e2af7b509c4e51eda28d0b21f4` added two tests for identical revocation and compromise dates.
- Push CI #47032115440 and PR CI #47032122651 failed after 438 tests with two failures: the verifier arbitrarily returned revocation-specific statuses because the minimum-date selection retained the first list item on a tie.
- Classification: implementation status-classification defect. The test correctly identified an ambiguous timeline; no unique earliest cause exists when dates are equal.
- Fix commit `737aa4230bebc9cc4452db741d839b81a8c126f7` returns `VALID_PRE_TRUST_TERMINATION` for a pre-cutoff signature when trust has since ended, and `KEY_TRUST_TERMINATED` for a signature issued on/after the shared cutoff. Both reasons name both causes.
- Exact corrected-head CI is pending. Earlier failed runs remain part of the permanent experiment history.


## 2026-12-03 — NCA-2.0z strict key-date format probe

- Added four test groups in probe commit `36589336501facd7ad117f867472977b79656d8d`: registry date canonical form, empty optional trust dates, envelope issue date, and verification date.
- Push CI #47034898858 and PR CI #47034904929 both failed after 442 tests with seven assertions. `date.fromisoformat` accepted compact and week-date formats; empty optional strings bypassed validation; envelope and verification date paths shared the permissive parser.
- Classification: genuine date-input validation defect, not infrastructure or test-fixture failure.
- Corrected in `d5f55939f0d3287bfd961895d15d6230dff47b36`: enforce lexical `YYYY-MM-DD`, validate calendar correctness and canonical round-trip, and treat only `None` as an absent optional trust date.
- Exact corrected-head Push/PR CI is pending. The original failing run IDs and assertions are retained here and in the permanent experiment archive.


### 2026-12-03 — strict key-date correction exact-head CI

- Corrective code commit `d5f55939f0d3287bfd961895d15d6230dff47b36` passed Push CI #47035356745 and PR CI #47035363445.
- Archive commit `0249a3c4780702ccf56cfdfb3fa0bc07ca0442e8` passed Push CI #47035458738.
- Development-log commit `f7995979ce3790b6e37605b8b5c0f150e180957d` passed Push CI #47035465923 and PR CI #47035468248.
- Current-state commit `eece4bd5036d2eff1569f7001ae69880ec1efeaa` passed Push CI #47035497504 and PR CI #47035505707.
- The initial strict-date probe failures remain preserved; these successful runs validate the correction and its documentation rather than replacing the negative result.
- Follow-up boundary probes will cover impossible calendar dates, non-string date inputs, leap-day validity, and malformed dates at every public entry point.


## 2026-12-03 — NCA-2.0z key-registry chronology date-boundary probe

### Question
Does the strict canonical date parser also reject impossible calendar dates and non-string values, while accepting valid leap days?

### Probe and result
- Test-only commit `35e79df9a60d03f3422f0c0eda4336e944e5a4dc` added impossible-date cases for registry status fields, non-string inputs at registry/envelope/verifier entry points, leap-year and non-leap-year February 29 cases, and invalid envelope issue-date verification.
- Exact-SHA Push CI #47036255424 and PR CI #47036258541 both passed.
- The envelope carrying an impossible issue date is rejected as `INVALID_PAYLOAD`; impossible registry dates and non-string date inputs raise `ValueError`.
- No implementation correction was needed for this boundary probe. The earlier failures for permissive ISO spellings and empty optional strings remain preserved in the chronology archive, together with the corrective implementation and its successful CI.

### Conclusion and limits
The tested public date entry points now have coverage for canonical spelling, calendar validity, type validation, and leap-day behavior. This does not create trusted timestamps or prove when a key was actually compromised or revoked; those still depend on external trust and governance mechanisms.


## 2026-12-03 — research-direction audit

### Review basis
Reviewed `README.md`, `CURRENT_STATE.md`, `docs/ARCHITECTURE.md`, `docs/RESEARCH_PROTOCOL.md`, `docs/DEVELOPMENT_MEMORY.md`, and the NCA-2.0x/2.0y/2.0z scope documents against the active research branch.

### Finding
The project direction has not changed: NCA remains a CPU-first, offline, inspectable system with one central cognitive core, explicit evidence/provenance, bounded symbolic reasoning, and UNKNOWN for unsupported claims. The recent 2.0z key lifecycle and chronology work is related to evidence integrity, but it is supporting infrastructure and does not demonstrate new cognitive learning or reasoning. Production cognition modules remain unchanged. Treating this infrastructure work as if it completed the cognitive model would be a material overclaim.

### Corrective direction
- Close the current key-date chronology work after the documented exact-head and documentation CI checks; do not automatically open another cryptographic-hardening experiment.
- Return the mainline to the cognitive loop. First write a design and acceptance plan for how the validated evidence lifecycle affects `CognitiveCycle`: correction followed by re-inference, proof provenance, conflict/UNKNOWN behavior, and snapshot/restore equivalence.
- Keep implementation isolated until the design and adversarial test matrix are reviewed. Keep numeric concept discovery separate from symbolic fact reasoning until a justified representation bridge is tested.
- Continue preserving all failures and negative results, and keep future growth-album content grounded in the actual experiment archive.

### CI closure
The preceding chronology archive, current-state, and development-log updates all passed their exact-SHA Push and PR workflows: #47036787617/#47036792619, #47036802237/#47036810826, and #47036823551/#47036830270 respectively.


## 2026-12-03 — cognitive-cycle/evidence-lifecycle integration design (not implemented)

- Added `docs/NCA_COGNITIVE_LIFECYCLE_INTEGRATION_DESIGN_01.zh-CN.md` after auditing the architecture, research protocol, current state, and NCA-2.0x/2.0y/2.0z scope documents.
- Main finding: the direction remains one central, offline, CPU-first inspectable cognitive core. Recent key-registry/cryptographic work is supporting evidence-integrity infrastructure, not a cognitive capability; continuing it without a concrete blocker would risk scope drift.
- The design proposes one authoritative evidence history, ACTIVE-only inference projection, separate lifecycle and cognitive-interaction event streams, and an explicit non-lossless migration warning for old schema-v1 snapshots.
- It defines acceptance tests for correction/retraction followed by re-inference, provenance, conflict/UNKNOWN, multi-source scope, atomic failure, snapshot restoration, adversarial event replay, and held-out composition.
- No production code was modified. No integrated lifecycle capability is claimed. The next implementation requires review of the design and test matrix first.


### Direction-audit documentation amendment

- README research-status paragraph was stale and still led with NCA-2.0p diagnostics despite the validated 2.0x/2.0y work and 2.0z evidence-lifecycle branch. Updated it to distinguish the bounded symbolic cognitive baseline, held-out synthetic composition, supporting evidence-integrity infrastructure, separate numeric concept research, and the design-only next step.
- README update commit: `d770ee823f948f374572716fefb584553049a033`.
- This is a documentation alignment correction; it does not change implementation or capability claims.


## 2026-12-03 — second-pass code review of cognitive integration design

- Inspected the concrete implementations of `CognitiveCycle`, `EvidenceLifecycle`, `FactMemory`, and `InferenceEngine`, plus the existing cognitive-cycle tests.
- Identified a key integration requirement not explicit enough in the first design: inference proofs contain serialized Fact data but no stable lifecycle `evidence_id`. The integration must map every proof fact to stable evidence IDs, including multiple IDs for identical observations that FactMemory projection deduplicates.
- Historical answer events may preserve proof references for audit, but each new question must recompute from current ACTIVE evidence; cached answers must not become inference inputs.
- Added concrete candidate APIs, schema-v2 snapshot fields, explicit non-lossless v1 migration constraints, and a named regression test list to the design document.
- No production implementation was changed. This remains a design review and a narrow provenance-mapping prototype is the next gate.


## 2026-12-03 — NCA-2.0z-PROOF-PROVENANCE-06

- Added isolated active evidence projection in `nca/evidence_projection.py`; tests in `tests/test_evidence_projection.py`.
- The prototype maps each proof fact to stable `evidence_ids`, retaining multiple IDs where FactMemory deduplicates exact repeated observations. Distinct sources remain separate; only ACTIVE records enter the projection; proof annotation rejects facts outside it.
- Six focused tests passed. Exact test commit `4c5be8213d93233600c7bd01758be4c37d3e6f11`: Push CI #47044278740 and PR CI #47044276726 both passed.
- Archived as `experiments/NCA-2.0z-PROOF-PROVENANCE-06/README.md`.
- This is not yet CognitiveCycle integration and does not alter inference rules or establish a learning capability. Next gate is correction/retraction and snapshot/restore cross-reference testing.


### NCA-2.0z-PROOF-PROVENANCE-06 follow-up

- Added five follow-up tests for correction/re-inference using replacement IDs, snapshot/restore, retraction persistence, failed-correction atomicity, and stale proof rejection.
- Test commit `d47daf1a2ec3ff3b290e61b7dde37767ad1c0803`: Push CI #47045180534 and PR CI #47045173309 both passed. Combined with the first six cases (Push #47044278740 / PR #47044276726), 11 focused cases passed.
- Archive and current-state record updated. This remains an isolated provenance projection prototype, not a completed CognitiveCycle integration.




## 2026-12-03 — NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-07 exact-head result

- Added isolated candidate `nca/lifecycle_cognitive_cycle.py` with schema-v2 snapshots; legacy `CognitiveCycle` remains unchanged.
- Thirteen focused tests cover legacy compatibility, stable proof evidence IDs, duplicate-observation provenance, retraction/correction, conflict recomputation, source scoping, atomic correction failure, snapshot/restore, historical-boundary validation, and held-out composition after correction.
- Critical replay hardening reconstructs the ACTIVE evidence projection at each historical answer's recorded lifecycle event sequence, reruns the existing `InferenceEngine`, reattaches stable IDs, and compares the full recomputed result to the stored answer.
- Exact candidate HEAD `1e703ca64cee5af9658f128b1076f6f87abf5e3e`: Push CI #47056136224 and PR CI #47056142996 both passed.
- Permanent archive: `experiments/NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-07/README.md`.
- This remains an isolated research candidate. It does not replace the legacy cycle or demonstrate general learning, truth discovery, a foundation model, or large-scale training readiness.
- Next adversarial gate: nested schema/type strictness, interaction duplication/reordering, question/result/proof tampering, malformed evidence IDs, atomicity across both streams, and replay cost for long histories.


## 2026-12-03 — NCA-2.0z lifecycle cognitive cycle adversarial isolation

### Probe and retained failures
- The adversarial aliasing probe at commit `682b8f3` exposed three real defects after 473 tests: mutation of an `ask()` return value could alter historical answers; mutation of nested snapshot data could alter history; mutation of caller-owned snapshot data after restore could alter restored history.
- Deep-copy isolation and private interaction storage were added in `d8df74d`, `6c4f83c`, and `7bb6dab`. Exact HEAD `7bb6dab239ba222e364d1e99179ca89ad50512b4` passed Push #47062602890 and PR #47062610889.
- Follow-up external-lifecycle aliasing probe `19570ab6e886170c09679eefb57b734af44cba86` failed Push #47067155681 / PR #47067164794, exposing a real constructor-input alias.
- Detachment and adversarial validation were added in `823be9013204ed1413fe7197c75113276ca63e56`. Push #47067227454 / PR #47067235200 failed one stale diagnostic assertion: expected text was outdated, while stricter evidence-ID validation correctly raised `historical proof fact has invalid evidence IDs`. Classified as test-oracle mismatch.
- Corrected assertion commit `a57c85b598e5d14ceddee42a92dbc0da5737b399` passed exact-SHA Push #47067318780 and PR #47067326331.

### Validated changes
- Candidate constructor detaches from caller-owned `EvidenceLifecycle` state by restoring a private copy.
- Public `lifecycle` view returns a detached lifecycle copy.
- `ask()`, `interactions`, and `snapshot()` do not expose mutable internal interaction history; restore detaches from caller-owned snapshot objects.
- Event summaries and proof-fact evidence IDs reject malformed types and duplicates.
- Interaction sequence/order, tampered question/answer, and duplicate evidence ID adversarial cases are covered.

### Bounded conclusion and next work
The exact-head CI validates these tested alias boundaries and adversarial input cases only. It does not prove universal immutability or broader cognitive capability. Next, run long-history stress and failure-atomicity tests across both event streams; inspect nested result schema strictness and replay complexity. Preserve all failures as append-only experiment history. PR #41 remains open/unmerged.


## 2026-12-03 — NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08 long-history stress

### Optimization review
- Reviewed historical replay cost in `nca/lifecycle_cognitive_cycle.py`. The prior validator rescanned event prefixes and rebuilt the evidence-record lookup for each interaction.
- Commit `fc89808969e54d06d8684504e667540abc9e46c0` now builds the record lookup once, advances ACTIVE evidence incrementally across ordered lifecycle boundaries, and reuses the historical memory view for interactions sharing a boundary.
- The validator still reruns the inference engine independently for every historical answer and compares the full result. This avoids using cached answers as inference inputs.
- This removes repeated prefix scans and redundant lookup construction; it is not a claim of linear total runtime or production throughput.

### Stress test and retained failure
- Stress test commit `99325856dcd8ca362a8303aadb910cd65151b5a4` added four tests: 500 evidence records with 250 retractions and one correction; snapshot/restore across answer boundaries; tampered historical evidence reference; tampered event order; and distinct repeated same-boundary audit interactions.
- Push CI #47083295859 and PR CI #47083305268 failed because the tampered-proof test expected the later `historical answer` diagnostic. Restore correctly rejected the earlier evidence-ID summary/proof mismatch. Classified as a test-oracle precedence mismatch, not an implementation defect.
- Corrected expectation commit `52dbe00ca92929667117e2a507e44e2664db5924` expects `evidence ID summary does not match its proofs`.
- Exact-SHA Push CI #47083567604 and PR CI #47083578955 both succeeded against `52dbe00ca92929667117e2a507e44e2664db5924`.

### Conclusion and next gate
The enumerated deterministic stress, restore, repeated-boundary, and tamper cases pass. The initial failing test run remains part of the permanent record in `experiments/NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08/README.md`; the corrected pass does not erase it. The candidate remains an isolated integration around the bounded symbolic reasoner, not a general learning model or large-scale training system. Next, test nested snapshot/result mutation and interaction-boundary adversarial cases without brittle timing thresholds. PR #41 remains open and unmerged.


## 2026-12-03 — NCA-2.0z lifecycle snapshot schema-version type defect

### Probe and retained failure
- Test commit `4726ca35b005eab09578d4f340a4de3165b8b0b0` added malformed schema-version inputs `2.0`, `True`, and `"2"`.
- Push CI #47085453294 and PR CI #47085463517 failed. The float `2.0` was accepted because Python considers it equal to integer `2`; bool and string were already rejected. This exposed a real restore-validation defect.
- The failed run is retained; it is not reclassified as a test-oracle problem.

### Correction and verification
- Fix commit `e70215331819980bb78c37cd08483f5b7cdf1240` adds exact integer-type validation before the supported-version equality check.
- Push CI #47086193266 and PR CI #47086202927 both succeeded against exact HEAD `e70215331819980bb78c37cd08483f5b7cdf1240`.
- Permanent experiment amendment: `experiments/NCA-2.0z-LIFECYCLE-COGNITIVE-CYCLE-08/README.md`.

### Bounded conclusion and next gate
The tested float, bool, and string schema-version impostors are rejected by the corrected restore boundary. Nested snapshot/result schema strictness remains a separate open test surface. Continue with adversarial nested mutation and interaction-boundary cases; preserve failures and avoid brittle timing thresholds. This is a software-integrity result, not evidence of general learning or model-scale readiness. PR #41 remains open and unmerged.

## NCA-2.0z-MULTIHOP-LIFECYCLE-09 — 多跳推理的证据生命周期

### 实验与结果
- 提交 `824810fde43d582a17b00bb7c2f7dc82770be058` 新增两个测试：多跳证明在撤回后保持历史 provenance、纠错只影响新推理且旧证据不再被引用。
- Push CI #47096269017 与 PR CI #47096277225 均成功，且对应同一提交 SHA。
- 关键观察：旧交互证明按回答时的生命周期边界重算验证；当前问题只使用当前 ACTIVE 证据。

### 结论边界
该实验验证既有 IS_A 传递规则与生命周期机制的组合，不证明自动知识发现、自然语言泛化、统计学习、因果推理或通用智能。完整记录见 `experiments/NCA-2.0z-MULTIHOP-LIFECYCLE-09/README.md`。PR #41 保持未合并。


## 2026-12-03 — NCA-2.0z 测试发现缺陷审计与多路径推理

### 测试发现缺陷：保留原始错误

- 审查多跳测试文件时发现，提交 `824810fde43d582a17b00bb7c2f7dc82770be058` 的两个新增测试位于 `if __name__ == "__main__": unittest.main()` 之后，且不在测试类内；标准 unittest discovery 不会发现它们。
- 因此 Push CI #47096269017 和 PR CI #47096277225 的成功不能作为这两个测试已执行的证据。这是测试组织缺陷，不能包装为推理实现通过。
- 修正提交 `c68951a969b1bf00903d41937419353b938d0fcd` 将测试移入 `LifecycleCognitiveCycleTests`，main guard 移至文件末尾。Push CI #47099423946、PR CI #47099430868 均对同一 SHA 成功，85/85 步。
- 永久记录：`experiments/NCA-2.0z-TEST-DISCOVERY-10/README.md`。

### 多路径推理实验

- 测试提交 `9f2a0392b3ed6e9b716712442ab8f0746fcde02a` 新增双路径证明测试：路径 A 与路径 B 分别由两条 IS_A 事实组成，均指向同一结论。
- 撤回路径 A 的一个前提后，当前答案仍为 DERIVED，且只保留路径 B 的证据 ID；撤回路径 B 的前提后答案为 UNKNOWN。
- 快照恢复保留初始双路径历史证明、单路径历史证明及最终 UNKNOWN 历史回答。
- Push CI #47100414602、PR CI #47100421912 均对同一 SHA 成功，完整 84 步完成。
- 永久记录：`experiments/NCA-2.0z-MULTIPATH-11/README.md`。

### 结论边界与下一步

本轮验证的是有限 IS_A 传递规则下的多路径证明枚举、局部证据撤回和历史回放。不同证据路径不等于独立采集来源，也不证明来源真实、陈述为真或具备自动知识发现能力。下一轮优先测试正反证据并存时的冲突识别，以及证据不足时 UNKNOWN 边界是否稳定；不扩张到与认知目标无关的基础设施。PR #41 仍保持开放且未合并。


## 2026-12-03 — NCA-2.0z-DUPLICATE-EVIDENCE-12

- 原始测试提交 `ac99f76e63cb918c26cecbde15ccb4ed7afc544b`：Push #47108769774、PR #47108778641 均失败。498 项测试中仅新增断言失败，原因是测试错误地预期不同来源的相同命题只会产生一条 proof。Fact.key 包含 evidence 文本和 source，因此这是测试 oracle 缺陷，不是已证实的实现缺陷。
- 失败与分类保存在 `experiments/NCA-2.0z-DUPLICATE-EVIDENCE-12/README.md`。
- 修正提交 `2a6366dc24c80c324b327482653fce18009ce1cb`：Push #47109387118、PR #47109395641 均成功，85/85。
- 结果：两条不同记录可分别提供 DIRECT 支持；撤回一条不影响另一条；全部撤回后 UNKNOWN；历史交互与快照保留原始证据 ID。
- 不得把不同 source 标签解释为现实世界来源独立性的证明。


## 2026-12-03 — NCA-2.0z-NEGATIVE-INHERITANCE-13

- 新增测试 `test_negative_requirement_is_not_inherited_from_superclass`：上位类负向 REQUIRES + 子类 IS_A 不足以推出子类负向 REQUIRES，结果必须 UNKNOWN；子类直接负向证据可产生 DIRECT/false；撤回后回到 UNKNOWN。
- 精确代码提交 `0818c7f3ca35e05075cb079ef5f262df40cb72c7`：Push #47110953282 与 PR #47110963002 均成功，85/85。
- 永久实验档案：`experiments/NCA-2.0z-NEGATIVE-INHERITANCE-13/README.md`。
- 该实验锁定当前规则的保守边界，不把否定属性自动推广到子类；不据此声称一般语义理解或现实属性推理。


## 2026-12-03 — NCA-2.0z-ORDER-INVARIANCE-14 证据输入顺序不变性

- 测试提交 `936ab6ef28fdd650429fd4085c2429f7338904a8` 新增 `test_conflict_and_proof_paths_are_invariant_to_evidence_insertion_order`。
- 固定五条蕨类/植物/水的合成证据，分别按正序、逆序和交错顺序输入。三种顺序查询“蕨类需要水吗？”均得到 CONFLICT 且 polarity=None。
- 规范化证明集合在三种顺序下完全一致：两条正向派生路径和一条直接负向证据；同时核对 evidence ID 到来源标签的映射，并验证每次 snapshot/restore。
- Push CI #47130677031 与 PR CI #47130690348 均对同一精确 SHA 成功，85/85 steps。
- 永久档案：`experiments/NCA-2.0z-ORDER-INVARIANCE-14/README.md`。本实验是固定小样本确定性测试，不证明现实来源独立或一般化认知能力；历史失败仍按原档案保留。


## 2026-12-03 — NCA-2.0z-QUESTION-ORDER-15 提问顺序与证据状态隔离

- 测试提交 `a0ded796d925754307f627b45c072778cec45f6c` 新增 `test_question_order_does_not_change_answers_or_evidence_state`。
- 三条固定知识和三个固定问题，使用三种提问顺序；DERIVED、DERIVED、UNKNOWN 结果保持一致。
- 查询前后 lifecycle snapshot 一致；重复查询结果一致且不修改证据状态；snapshot/restore 一致。
- Push CI #47133255542、PR CI #47133268405 均对同一精确 SHA 成功，85/85 steps。
- 永久档案：`experiments/NCA-2.0z-QUESTION-ORDER-15/README.md`。结论只覆盖当前固定测试范围，不外推为通用认知能力。


## 2026-12-03 — NCA-2.0z-HISTORICAL-BOUNDARY-16 历史回答证据边界篡改

- 新增测试 `test_restore_rejects_historical_answer_boundary_moved_past_conflict`：先记录 DIRECT 历史回答，再追加相反证据形成 CONFLICT；篡改早期交互的生命周期边界，使其越过后续冲突证据，验证 snapshot restore 必须拒绝。
- 精确代码/测试提交 `d686981db14367623880fc9e106054ab80992d79`：Push CI #47137772727 与 PR CI #47137792878 均成功，85/85 steps。
- 永久档案：`experiments/NCA-2.0z-HISTORICAL-BOUNDARY-16/README.md`。
- 结论：当前候选在该确定性对抗案例中能够检测历史答案与伪造证据边界之间的不一致。该结果不代表防篡改存储、可信时间或来源真实性；未改变推理规则及旧版 CognitiveCycle。



## 2026-12-04 — NCA-2.0z-HISTORICAL-BOUNDARY-16 测试发现修正与精确验证

### 保留的缺陷历史
- 原始测试提交 `d686981db14367623880fc9e106054ab80992d79` 将新增测试放在 main guard 之后且置于测试类之外，标准 unittest discovery 未执行该断言。因此 Push #47137772727、PR #47137792878 的成功不能证明该实验断言通过。
- 中间修正提交 `7b1317f7a7cc7f1c970664ae759ced8e257c5e6c` 未完整恢复方法声明；最终修正提交为 `eee10032b188996bfc98140a82e40e17a0a61807`。以上历史均不覆盖、不删除。

### 修正结果
- 测试 `test_restore_rejects_historical_boundary_shift_across_later_conflict` 已位于 `LifecycleCognitiveCycleTests` 类内，并处于模块 main guard 之前。
- 精确 SHA `eee10032b188996bfc98140a82e40e17a0a61807` 的 Push CI #47248996278 与 PR CI #47249001618 均成功。
- 分类：原问题是测试放置/发现缺陷，不是已证实的推理实现缺陷。修正后的断言验证 restore 在历史边界被移动到后续冲突之后时拒绝该快照。
- 结论仅限这一种确定性边界篡改案例；不证明防篡改存储、可信时间、来源真实性或一般认知能力。永久档案已追加 Amendment 2。


## 2026-12-04 — NCA-2.0z-CORRECTION-HISTORY-17 纠错后的历史问答隔离

### 研究问题
显式纠错后，旧问答是否保持回答当时的证据身份；新问答是否只引用替换后的证据；快照恢复是否保留两套历史边界？

### 测试与结果
- 精确测试提交 `1ea67ab80dfdc2916e3a7eebe7dfb4f4d34c98d5` 新增 `test_correction_preserves_historical_answer_and_rebinds_new_answer`。
- 初始证据“树属于动物。”支持旧问题 DIRECT，并绑定原 evidence ID。
- 将原证据纠正为“树属于植物。”后，旧问题转为 UNKNOWN；新问题得到 DIRECT，证明只绑定 replacement evidence ID。
- Snapshot/restore 后交互状态保持 DIRECT/UNKNOWN/DIRECT；第一条历史 DIRECT 仍引用旧 ID，最后一条 DIRECT 只引用替换 ID。
- Push CI #47255339027 与 PR CI #47255347082 均 success，且针对同一精确 SHA。
- 永久实验档案：`experiments/NCA-2.0z-CORRECTION-HISTORY-17/README.md`。

### 结论边界
本实验只验证当前隔离候选中一个确定性纠错/历史问答场景。它不证明自主事实发现、现实事实真伪判断、一般语言理解、因果推理、神经基础模型或大规模训练就绪。没有修改推理规则或旧版 `CognitiveCycle`；PR #41 保持开放且未合并。


## 2026-12-04 — NCA-2.0z-CONTINUOUS-CORRECTION-18 连续纠错链与历史证据谱系

### 研究问题与测试
- 检验同一证据连续 A→B→C 两次显式纠错后，superseded_by 链、ACTIVE 投影、历史回答证据身份及 snapshot/restore 是否一致。
- 精确测试提交 `90269ac67a7b3a8435a55d35265d2bf70998b308` 新增 `test_two_consecutive_corrections_preserve_full_evidence_lineage`。
- 测试覆盖：A→B→C 状态与链接；OBSERVED/CORRECTED/CORRECTED 事件序列；六条历史问答的证据身份；快照往返；当前 C 只引用 C；篡改 A.superseded_by 后恢复拒绝。

### 结果
- Push CI #47258513800 与 PR CI #47258521253 均 success，针对同一精确 SHA。
- 结果支持当前隔离候选中的线性连续纠错链和历史问答边界一致性。

### 结论边界与后续
- 这是确定性符号软件测试，纠错仍由显式操作触发；不证明自主学习、现实事实真伪判断、并发分支一致性、来源独立性、神经基础模型或大规模训练能力。
- 永久实验档案：`experiments/NCA-2.0z-CONTINUOUS-CORRECTION-18/README.md`。
- 下一步研究多分支纠错及竞争修订分支的状态隔离；先定义并发与分支语义，再实现。PR #41 保持开放且未合并。


## 2026-12-04 — NCA-3.0 研究方向校准：从学习到解决问题

### 方向决策

- 将 NCA 的长期目标明确为一套完整的认知方法模型，而不是一个参数更少的神经网络：经验学习、概念形成、知识组织、推理、规划、行动、结果验证、纠错、技能沉淀和迁移。
- 神经网络、概率方法、符号规则、搜索和其他算法均可作为局部工具；不预设任何单一工具是全部认知能力的唯一来源。
- 评价重点转向独立任务上的有效能力、泛化、纠错、迁移和单位资源成本。CPU-first 与分布式节点是约束和研究手段，不是能力证明。

### 当前实现与目标差距

- 2.0x/2.0y：有限中文事实解析、事实记忆和两条显式规则的符号推理及合成 held-out 组合测试。
- 2.0z：证据生命周期、显式纠错、历史回答与来源身份保留；不是自主事实发现。
- 数值概念学习轨道：提供无监督概念形成研究资产，但已有误合并、漏检和噪声敏感等限制，不能直接称为语义理解。
- 当前尚无完整的“学习到解决”系统，尚未证明从有限经验自主形成可迁移能力。

### 新研究基线

- 新分支：`research/nca-3-0-learning-to-solution-model`，从 PR #41 的当前 HEAD `4eaf754d4632156ecf53c2c0a0acb02b9b94dd5c` 创建，保持 2.0z 与 3.0 研究工作隔离。
- 设计文件：`docs/NCA_3_0_LEARNING_TO_SOLUTION_MODEL.zh-CN.md`。
- 第一项实验提案：NCA-3.0-LEARNING-01。检验普通 CPU 学习器能否从不含目标规则的有限观察中提出可解释概念、识别反例边界，并将概念包迁移到干净节点，在新实体和新组合上通过独立 held-out 测试。
- 对照记忆基线、研究者编写的固定规则基线和通用学习器；严格隔离训练、验证、held-out 数据；检查目标标签/规则泄漏。
- 报告准确率、精确率/召回率、未知拒绝、边界质量、迁移保持率、时间、峰值内存、存储与通信成本。

### 状态与下一步

- 本轮只完成研究方向和实验协议提案；没有实现学习器，没有运行 NCA-3.0 学习实验，也没有核心假设通过的结论。
- 下一步先冻结数据生成器、任务划分、泄漏审计、基线和失败判据，再编写最小通用学习器。禁止把预先写入目标答案的规则程序包装成自主学习。
- 失败、无效和负面实验继续永久留档；PR #41 保持开放、未合并。


## 2026-12-04 — NCA-3.0-LEXICON-01 双语词汇记忆最小基线

### 研究问题

先让普通 CPU 上的 NCA 能从本地汉英词条文件建立基础词汇记忆，完成单字组词、汉英互查和英文拼写等最基本任务，并对未收录词明确返回 UNKNOWN。

### 实现

- 新增 `nca/lexical_learning.py`：原子加载词条、校验 schema 和重复词条、建立中英词汇索引与汉字组词索引。
- 新增 `data/lexicon/starter_zh_en.json`：NCA 自编 CC0 起步词表。
- 新增 `tests/test_lexical_learning.py`：覆盖加载数量、汉英双向映射、单字组词、英文拼写、未知词拒绝、加载失败原子性和学习前调用保护。
- 新增 `experiments/run_lexical_learning.py` 与实验档案 `experiments/NCA-3.0-LEXICON-01/README.md`。
- 新增专用 workflow `.github/workflows/nca-3.0-lexical-learning.yml`，只针对本实验运行测试与 smoke evaluator。

### 结论边界

该实现只是受控词表的记忆与检索基线；词义、翻译和汉字组成关系均由数据直接提供。它没有从原始文本自主学习词义、没有词语切分/发音/语法学习，也不能作为完整汉语或英语能力的证据。下一步应使用许可清晰、来源可追溯的更大词典，并设计遮蔽词义和 held-out 语境任务，检验是否真正从例句和上下文中形成概念。

### 状态

代码与档案已提交到独立 NCA-3.0 分支；CI 尚待确认。没有覆盖此前失败实验，也没有修改或合并 NCA-2.0z PR #41。


## 2026-12-04 — NCA-3.0-LEXICON-01 用户本机验证与数据计数校正

- 用户在本机运行 `python3 -m nca.lexical_learning --data data/lexicon/starter_zh_en.json`，实际加载 54 条词条：中文 29、英文 25。早先开发记录提及 53 条，是计数记录错误；词表文件和实际运行结果均为 54。
- 用户实测火/火山/学生、words 火、en train、spell student 均返回预期结果；未收录的“你好”返回 UNKNOWN。
- 裸输入“火”不作为查询命令，CLI 提示“请输入内容”；当前要求显式 `zh 火`。将其记录为后续 CLI 易用性改进候选。
- 精确 HEAD `183acfe050021c56a595c66b40279e5927f73f92` 的全仓库 PR CI #47277925084 最终 success（85/85 steps）；专用 Push #47277919720 与 PR #47277925020 均 success。
- 人工验证与有限结论已补入 `experiments/NCA-3.0-LEXICON-01/README.md`。这仍是数据驱动的词汇记忆/检索，不是从上下文自主形成词义。


## 2026-12-04 — 用户主导的语言学习任务目标与文章学习流程

- 用户明确部署后的交互愿景：下达“学习中文”任务后，NCA 自己规划持续学习；给它一篇文章后，NCA 从原文逐层处理字、词、句和篇章，形成候选知识并通过新材料验证。
- 新增 `docs/NCA_3_0_USER_DIRECTED_LANGUAGE_LEARNING.zh-CN.md`，定义原始材料留存、段落/句子/字符定位、中文分词多候选、词义/词性上下文归纳、句法候选、篇章主旨证据、反例、held-out 评测、学习报告与长期课程任务。
- 将“学习中文”定义为长期可分解任务；每个能力层级必须有独立验收，不能按文章数量或词条数量宣布掌握。
- 明确不允许把固定模板、现成 NLP 工具输出、词频统计或原文复述包装为自主学习。
- 下一步仍先做 LEXICON-02 上下文概念归纳，建立不泄漏目标词义的最小实验，再进入文章摄取；此文档不表示上述能力已实现。


## 2026-12-04 — NCA-3.0 基础方向收敛：认知与学习

### 决策

- 用户明确 NCA 的第一基础是“认知、学习”两项通用能力。
- 认知负责观察、区分、表示、关联、提出假设、推断和识别未知；学习负责从材料、经验、行动结果与反馈中形成知识/技能，验证、修订、巩固和迁移。
- 中文、英语、数学、文章阅读和解决问题均作为任务层，不在认知核心中预置领域知识或专用流程。
- 分离基础学习协议（如何学习）、用户任务（学习什么）和材料/经验（从哪里学习）。系统级学习指令是流程约束，不等于能力已经具备。

### 文档

- 新增 `docs/NCA_3_0_COGNITION_AND_LEARNING_FOUNDATION.zh-CN.md`。
- 定义候选认知学习循环、知识状态与生命周期、通用任务接口、失败留档规则和禁止的能力夸大。
- 研发门槛建议：COGNITION-FOUNDATION-01 → LEARNING-PROTOCOL-01 → LEARNING-CYCLE-01 → LEXICON-02 → ARTICLE-01/02 → TRANSFER-01。

### 当前边界

- 本次仅建立研究基线和协议文档；没有实现通用学习循环，没有声称 NCA 已能自主学习中文或理解文章。
- LEXICON-01 仍只是显式词条记忆/检索对照，不升级为自主学习成果。
- PR #42 与 PR #41 均保持开放且未合并。
\n\n## 2026-12-04 — COGNITION-FOUNDATION-01 原始观察与候选表示边界\n\n### 研究问题与实现\n\n- 将认知基础的第一个可验证边界限定为：原始输入与解释分离，候选表示必须可回溯到原文，候选不得自动升级为事实。\n- 新增 `nca/cognition.py`：Observation 保存原文、来源标识、模态和 SHA-256；Representation 保存候选类型、值、原始观察引用和精确字符区间；CognitiveRecord 提供追加式记录与严格快照恢复。\n- 表示区间使用 Python Unicode code-point 左闭右开索引；不等同于 UTF-8 字节偏移或 UI grapheme cluster。\n- 相同内容的不同观察记录不会被合并；内容哈希不能证明来源独立。\n- 新增 14 项 focused tests，覆盖原文保留、哈希篡改、ID 冲突、跨来源重复内容、span、候选状态、快照和 schema。\n- 永久实验档案：`experiments/COGNITION-FOUNDATION-01/README.md`。\n\n### 结论边界\n\n该实现只建立数据完整性和可追溯性支架。Representation 仍由调用者提供，系统没有自动识别实体、概念或语义；不得宣称已实现自主认知或语言学习。CI 结果须以最新精确 HEAD 的实际运行记录为准。\n

## 2026-12-04 — COGNITION-FOUNDATION-01 CI failure and append-only identity correction

- Exact failing run: full repository PR CI #47285306367 on `282c876ede4f1cbf8031e18457019e059df4a474`; 527 tests executed, one failed: `test_duplicate_representation_is_idempotent_but_conflict_rejected`.
- Root cause: `add_representation` validated a conflicting reused-ID payload's source span before checking the append-only identity constraint. The observed exception therefore masked the intended ID conflict.
- Permanent failure evidence: `experiments/COGNITION-FOUNDATION-01/CI-FAILURE-01.md`.
- Correction commit: `ef3560414bc29afb55f5378b9df8333bc6ffd271`. After verifying the referenced observation exists, check whether the representation ID already exists. Exact payload retries are idempotent; different payloads with the same ID fail as identity conflicts; only unseen IDs proceed to full validation.
- The failed run and its evidence are retained; the fix is a new commit, not a rewrite of history. Fresh CI must determine whether the correction is complete.


## 2026-12-04 — COGNITION-FOUNDATION-02 候选结构发现实验协议

### 研究目标

在不提供人工 Representation、词典、目标标签或语义答案的情况下，让候选发现器直接读取原始观察，提出可定位、可并存、可检验的表面结构候选。

### 协议决策

- 首版限于领域无关的连续子串重复统计与左右上下文分布，不使用中文专用规则、词典、分词器或外部 LLM。
- 同时保留重叠片段和竞争解释；每个候选必须保留来源 observation 与精确 span，且只能处于 CANDIDATE。
- 合成生成器的潜在结构真值与 evaluator 隔离；发现器不可读取。训练、验证、held-out、负控制和歧义控制严格分离。
- 对照无候选基线、频率基线和上下文发现器；报告边界质量、覆盖、错误候选、歧义过度合并、held-out、新组合和 CPU/内存成本。
- 成功结论严格限定于合成序列结构恢复，不等于词义、概念、语言理解或自主认知。

### 当前状态

- 协议文件：`docs/COGNITION_FOUNDATION_02_CANDIDATE_DISCOVERY.zh-CN.md`。
- 仅完成实验设计，没有实现算法、没有生成实验结果。
- FOUNDATION-01 的全仓库 CI 修复仍在验证；按门槛，待该 CI 通过后再开始 FOUNDATION-02 实现。


## 2026-12-04 — COGNITION-FOUNDATION-02 首轮候选发现器

### 实现

- 新增 `nca/candidate_discovery.py`。输入为原始 Observation，不接受词典、目标标签、参考切分或人工 Representation。按配置枚举连续子串，按重复值聚合，并输出确定性候选 ID、所有出现位置、来源、半开区间、左右字符上下文多样性和 CANDIDATE 状态。
- 重叠出现与重叠候选值均保留，不进行唯一分词决策。Unicode offset 遵循 Python code-point 索引，与 FOUNDATION-01 一致。
- 新增合成 evaluator：潜在 motif span 仅由生成器返回给评估器，发现器只接收 Observation。训练/held-out 使用不同随机种子；加入字符打乱负控制和精确 span 指标。
- 新增专用 GitHub Actions workflow，运行候选发现测试、评估器隔离测试和合成实验。

### 关键限制

当前算法本质上是**重复子串频率基线**。左右上下文只被记录为诊断信息，没有影响候选筛选。因此不能声称上下文理解或相较频率基线有收益。合成 motif 由生成器刻意重复，结果只能说明该受控结构任务上的恢复情况。

### 失败与修复

- 全仓库 CI run #47291824068，HEAD `4ca343df6a6aff35a57cbf1804c62dc242a62137`：538 项测试中 1 项失败。原因是 context_window=1 却断言两字符上下文。
- 永久失败档案：`experiments/COGNITION-FOUNDATION-02/CI-FAILURE-01.md`。
- 新提交 `fbfcf32e190e59d59e395f678439c599fd9a3579` 将测试窗口修正为 2。修复后的 CI 和实验结果待核验。

失败证据不覆盖；后续若再次失败，继续新增档案记录。


## 2026-12-04 — FOUNDATION-02 首轮质量失败与跨观察复现过滤

- 专用 workflow run `47292144728` 执行成功，但 baseline quality 不合格：train precision 0.299532 / recall 1.0 / F1 0.460984；held-out precision 0.344086 / recall 1.0 / F1 0.512000；negative control 51 candidates / 107 occurrences。
- 结果永久保存：`experiments/COGNITION-FOUNDATION-02/BASELINE-RESULT-01.md`。结论：单纯 substring frequency 的误报过高，不能作为可用的候选认知机制。
- 第二轮实现 `min_distinct_observations`，过滤只在少量独立 observation 中复现的片段；实验脚本扫描阈值 2..6，并在训练集、held-out、随机打乱负控制上同时报告指标。
- 该约束是独立观察复现/来源分布约束，不等于语义理解。第二轮实验等待 CI。


## 2026-12-04 — FOUNDATION-02 独立观察支持阈值扫描与 evaluator 测试修复

- 首轮重复子串基线 precision 过低，故增加 `min_distinct_observations` 参数，过滤只在少量独立 observation 中出现的模式。该过滤只提供复现证据，不表示语义理解。
- evaluator 现在对阈值 2..6 分别计算 train、held-out 和打乱字符负控制指标。
- 第二次 CI 失败档案：`experiments/COGNITION-FOUNDATION-02/CI-FAILURE-02.md`。根因是测试导入了已被动态阈值函数替代的旧 `CONFIG` 常量；提交 `9937a74f4f2051e83ef258d56e537a92e4496c31` 修复导入并验证阈值序列。
- 新 CI 结果待核验；旧失败记录保留。


## 2026-12-04 — FOUNDATION-02 独立观察支持阈值实验结果

- 专用 workflow run `47292589470` 成功执行候选发现、评估器隔离和合成实验。
- 结果档案：`experiments/COGNITION-FOUNDATION-02/SUPPORT-SWEEP-RESULT-01.md`。
- threshold=5：train precision 0.4764 / recall 1.0 / F1 0.6454；held-out precision 0.8421 / recall 1.0 / F1 0.9143；negative-control candidates 0。
- threshold=6：train precision 0.6194 / recall 1.0 / F1 0.7649；held-out precision 0.9368 / recall 0.9271 / F1 0.9319；negative-control candidates 0。
- 结论只限于受控重复 motif 合成材料。train 与 held-out 的精度不对称，不能选择一个阈值宣称普遍有效。下一步应攻击来源独立性假设、模板复制和分布漂移。


## 2026-12-04 — FOUNDATION-02 来源多样性过滤

- 在独立 observation 支持阈值后，进一步区分 observation_id 与 source_id。新增 `min_distinct_sources`，防止同一来源内部的重复被误当作跨来源复现。
- 新增来源多样性压力实验：8 个 synthetic source partitions，训练 48 条（每来源 6 条），held-out 24 条（每来源 3 条），阈值 1..8，包含随机打乱负控制。
- 发现器仍只接收原始观察与来源 ID，隐藏 motif span 只在 evaluator 中使用。
- 重要限制：source partitions 是一个合成生成器内的分组，不代表现实世界独立权威。此实验检验 provenance filtering，不证明语义一致或事实真实性。
- 专项 workflow 纳入新测试和实验；结果等待 CI。


## 2026-12-04 — FOUNDATION-02 来源多样性结果与下一轮反例方向

- 专用 workflow run `47293081738` 成功执行 source-diversity tests 与 sweep。
- 结果档案：`experiments/COGNITION-FOUNDATION-02/SOURCE-DIVERSITY-RESULT-01.md`。
- 阈值 5 在本次合成分区下 train P/R/F1=0.7164/1.0/0.8348，held-out=1.0/1.0/1.0；阈值 6 held-out recall=0.8958；阈值 7/8 过度过滤。
- 不能将同一生成器的 source partitions 称为现实独立来源。来源数量是 provenance 信号，不是独立事实证明。
- 后续反例：复制/模板来源、同源伪装、多生成器机制、motif family held-out、来源分布漂移。所有既有结果保留，不把 threshold 5 固化成通用规则。


## 2026-12-04 — FOUNDATION-02 完全复制来源伪装控制

- 在 source_id 多样性约束之上新增 `min_distinct_content_hashes`。每个 CandidateOccurrence 记录原始 observation 的 SHA-256 内容哈希。
- 新增 adversarial fixture：把完全相同的文本复制成多条 observation，并伪造多个 source_id。仅依赖 source_id 时会产生候选；要求至少两个不同内容哈希后应拒绝。
- 该控制只防止字节级完全复制，不防止 paraphrase、近重复、共享模板或协同生成。不能据此断言来源独立。
- 专用 workflow 正在验证。


## 2026-12-04 — FOUNDATION-02 完全复制来源伪装实验结果

- 专用 workflow run `47293475381` 成功，覆盖精确复制攻击。
- 8 个不同 observation_id/source_id 指向同一份字节级文本，未启用 content-hash diversity 时产生候选；要求至少 2 个不同内容哈希后候选数为 0。
- 结果永久保存：`experiments/COGNITION-FOUNDATION-02/COPY-ATTACK-RESULT-01.md`。
- 该机制仅检测完全相同内容，不能识别 paraphrase、near duplicate、shared template 或来源伪装。不能把 hash diversity 当作来源认证。


## 2026-12-04 — FOUNDATION-02 近重复内容家族过滤

- 新增完整观察级字符 shingle Jaccard 相似度，将近重复观察通过连通分量归为 content family。
- CandidateDiscoveryConfig 新增最少内容家族数、Jaccard 阈值和 shingle 长度三个参数。候选支持可分别要求 observation/source/content hash/content family 多样性。
- 新增攻击样本：仅尾部一个字符不同的内容带不同 observation/source/hash，测试内容家族约束能否阻止其伪装成两个独立材料；另设低相似度控制，避免过滤器把所有共享候选的文档都合并。
- 专用 workflow 新增近重复评估器测试与实验。
- 限制：只测表面字符相似；共享模板可能误合并，语义改写可能漏检，连通分量可能产生传递链式合并。结果待 CI，不宣称语义能力。


## 2026-12-04 — FOUNDATION-02 近重复内容家族实验结果

- 专用 workflow run `47294165078` 成功，提交 `7af00015a06907a2b6844b4a721ebcb876a23c92`。
- 近重复攻击 fixture 在无家族过滤时产生 17 个候选，启用家族过滤后 0 个；独立控制中的共同候选仍被保留。
- 结果归档：`experiments/COGNITION-FOUNDATION-02/NEAR-DUPLICATE-RESULT-01.md`。
- 结论限于受控字符串样本。Jaccard 字符片段只能测表面相似，不是语义改写识别；共享模板、低重叠改写、传递链式合并仍是未解决风险。
- 最新全仓库 CI run `47294165110` 查询时仍运行中，未见失败；不得提前宣布全仓库通过。


## 2026-12-04 — FOUNDATION-02 内容家族反例实验

- 新增三类对抗样本：共享模板误合并、低重叠改写漏检、连通分量传递链式合并。
- 测试预期不是证明算法有效，而是确认这些失败模式真实存在并被长期记录。隐藏的相关/不相关标签仅由 evaluator 使用，不输入发现器。
- 研究结论：单一字符相似度阈值无法同时解决模板来源、语义改写和来源独立性。下一阶段需要把表面重复、模板/来源家族、语义等价假设和来源认证拆成不同证据类型。
- 协议：`experiments/COGNITION-FOUNDATION-02/CONTENT-FAMILY-ADVERSARIAL-01.md`；CI 待完成。


## 2026-12-04 — FOUNDATION-02 内容家族反例实验结果

- 专用 workflow run `47294469507` 成功复现共享模板误合并、低重叠改写漏检、连通分量传递链式过度合并三类失败。
- 结果归档：`experiments/COGNITION-FOUNDATION-02/CONTENT-FAMILY-ADVERSARIAL-RESULT-01.md`。
- 研究决策：精确/近重复、模板/来源家族、语义等价假设、来源认证必须分开建模。不能通过调一个字符相似度阈值来宣称独立来源。
- 测试成功的含义是成功复现失败，不是算法能力成功。


## 2026-12-04 — COGNITION-FOUNDATION-03 竞争性假设与证据模型

- 新增 `nca/hypotheses.py`，保留多个同属一个 question_id 的候选解释；每个解释保存主张、预测和范围。
- 新增 SUPPORTS / CHALLENGES / LIMITS 三类证据关系，证据只能引用已登记的假设和观察。
- 实现追加式 ID 语义、幂等重试、冲突 ID 拒绝、候选状态约束、严格 snapshot/restore。
- 新增 8 项单元测试和专用 GitHub Actions workflow。
- 明确边界：不生成假设、不打分、不选赢家、不验证真伪、不主动选择测试。下一阶段才进入受控环境中的区分性实验选择。


## 2026-12-04 — FOUNDATION-03 区分性检验排序原语

- 新增 `nca/active_testing.py`：对候选检验计算假设两两预测不同的比例，按 separation ratio、不同结果数量和 test_id 稳定排序。
- 测试方案必须覆盖同一 question_id 下全部候选假设；可排除已执行的 test_id；完全相同的预测不作为有效区分检验。
- 新增 6 项测试并接入 FOUNDATION-03 workflow。
- 能力边界：预测和检验方案是外部输入，不是 NCA 自主生成；不判断预测正确性，不执行检验，不做概率估计或后验更新。


## 2026-12-04 — COGNITION-FOUNDATION-04 有限假设检验闭环

- 新增 `nca/learning_episode.py`：在有限测试预算内，选择区分性测试、调用外部环境、校验返回 test_id、将观察结果与每个候选假设的声明预测比较，并追加 SUPPORTS/CHALLENGES 证据。
- 停止条件：预算耗尽或无剩余区分性测试。报告明确保留全部 unresolved 假设，不选赢家、不提升 VERIFIED。
- 新增 `tests/test_learning_episode.py` 覆盖闭环、证据极性、无区分测试、预算上限和错误环境响应。
- 新增实验协议 `experiments/COGNITION-FOUNDATION-04/README.md`，并将测试接入 FOUNDATION-03 专项 workflow。
- 研究边界：假设、检验提案与预测仍由调用者提供；外部回调执行测试。本轮只验证闭环编排与证据保留，不证明自主发现、预测正确或真实世界泛化。


## 2026-12-04 — FOUNDATION-04 第二阶段：隐藏规则环境

- 新增 `nca/controlled_environment.py`，将隐藏规则留在评估端，学习端通过已注册 test_id 触发探针，只接收 Observation 与 outcome。
- 新增 `tests/test_controlled_environment.py`，对 parity 与 constant 两种隐藏规则做对照；隐藏规则改变时，证据极性必须反转。
- 补强 `nca/learning_episode.py`：EpisodeReport 保留完整原始观察；重复 observation_id 若内容不同则拒绝。
- 更新 FOUNDATION-03 专项 workflow，纳入隐藏规则环境测试；实验限制写入 FOUNDATION-04 档案。
- 限制：候选假设和预测仍由测试夹具给出；同进程接口不是安全沙箱。本阶段不声称自主发现或开放域学习。


## 2026-12-04 — COGNITION-FOUNDATION-05：观察驱动的受限规则归纳

### 研究问题
学习器能否不接收调用者手写的假设，而是只从训练观察中生成多个候选规则，并根据候选规则的预测差异自动构造区分性测试？

### 实现
- 新增 `nca/induction.py`，定义整数输入/离散输出的最小观察格式。
- 在明确公开的假设语言中枚举 modulo residue map 和 single-cut threshold map；仅保留与全部训练观察相容的候选。
- 从候选规则对探针的预测差异自动生成 `TestProposal`；任何候选无法预测的探针均跳过，不猜测未观察类别。
- 新增 `tests/test_induction.py`、`experiments/run_cognition_foundation_05.py`、实验档案和独立 CI workflow。
- 训练观察为 1→B、2→A、4→A；候选语法 max_modulus=2 导出 modulo-2 与 threshold-1 两种解释；probe 3 产生 B/A 分歧。评估端分别隐藏 parity 与 threshold 规则，验证证据极性反转。

### 关键边界
本轮首次实现“学习器在受限假设语言内生成候选”，但规则族由研究者预先定义，不能称为无先验的自主发现。当前只覆盖整数输入、离散输出和两类规则；单个 held-out probe 不能证明稳健泛化。没有外部 LLM/NLP 参与。

### 下一步
先核验 exact-head CI；再设计对抗样本：噪声标签、缺失输入区域、非整数/多变量输入、规则族之外的隐藏规则、训练/测试分布漂移，以及多探针下候选保留/淘汰是否可审计。失败必须另存，不覆盖本轮结果。


## 2026-12-04 — FOUNDATION-05 受限规则归纳实验结果

- 首次 push run `47297660147`：7 项 focused tests 通过，端到端 runner 因 PYTHONPATH 未包含仓库根目录失败。失败记录永久保存于 `experiments/COGNITION-FOUNDATION-05/CI-FAILURE-01.md`。
- 修复 workflow 使用 `PYTHONPATH=.` 后，exact implementation commit `6fcd2b6b51f7ce1bd86e239cfe778aa040c29bd4` 的 push run `47297760143` 成功；7/7 单元测试及端到端双隐藏世界实验均通过。
- 学习器从 1→B、2→A、4→A 自动产生 modulo-2 和 threshold-1 两个拟合候选，并推导 probe-3；隐藏 parity / threshold 环境使 SUPPORTS 与 CHALLENGES 极性反转。
- 结果档案：`experiments/COGNITION-FOUNDATION-05/RESULT-01.md`。
- 结论仅限研究者预定义的两类规则语法与单个受控探针。尚无噪声鲁棒性、广泛分布外泛化或自然语言学习证据。PR CI 和完整 NCA CI 需在最终文档 HEAD 继续核验。


## 2026-12-04 — COGNITION-FOUNDATION-06：受限归纳器对抗性评估

### 目标
不扩展 FOUNDATION-05 规则语法，先验证当前候选归纳器面对噪声、未知分区、分布漂移和语法外规律时的失败边界。

### 实现
- 新增 `nca/induction_evaluation.py`：只读评估候选规则，统计候选数量、总预测数、覆盖预测数、正确预测数、覆盖率、已覆盖准确率，并保留每条规则的逐样本预测。
- 新增 `tests/test_induction_evaluation.py`：验证 UNKNOWN 不被算作正确、语法外输出导致高覆盖但零正确、噪声标签使精确拟合候选消失、分布外评估指标按规则×样本对聚合。
- 新增 `experiments/run_cognition_foundation_06.py` 与独立 workflow。

### 对抗场景
1. parity 真值在更远输入区域的分布漂移。
2. 隐藏输出类别 C 不在候选规则语法中，检查候选是否会高覆盖地给出错误 A/B。
3. 输入分区未在训练数据中出现，要求保留 UNKNOWN 并报告零覆盖。
4. 一条标签噪声令 max_modulus=2 的 exact-fit 候选从 2 个降至 0 个。

### 边界
这是失败诊断，不是噪声鲁棒算法。没有概率建模、软约束、复杂度选择、开放规则语言或自然语言学习。测试通过表示诊断器正确揭示预期局限，不表示局限已被解决。


## 2026-12-04 — FOUNDATION-06 对抗评估结果与集成失败留档

- 首轮 Push run `47310453595` 在测试收集阶段失败：评估器文件被误提交到默认分支而不是 NCA-3.0 研发分支。永久记录于 `experiments/COGNITION-FOUNDATION-06/CI-FAILURE-01.md`；评估器源文件复制到研发分支的提交为 `6aa1caa620e115e651ef620356e0d523ea3cbed3`。
- 修复后 exact HEAD `50b11e29fde45a4a72b2a0043a64429fdcfc4e3f` 的 Push run `47310551742` 成功：5/5 诊断器测试通过，端到端压力脚本通过。
- 分布漂移：2 个候选对 4 个 held-out 输入共产生 8 项预测，正确 5 项；覆盖率 1.0，已覆盖准确率 0.625。
- 语法外输出 C：2 个候选均覆盖但均预测错误，覆盖率 1.0、准确率 0.0。
- 未观察分区：覆盖率 0.0，保持 UNKNOWN。
- 一条矛盾标签使 max_modulus=2 的 exact-fit 候选数由 2 降为 0。
- 结果归档：`experiments/COGNITION-FOUNDATION-06/RESULT-01.md`。结论是明确揭示失败，不是修复噪声鲁棒性。


## 2026-12-04 — COGNITION-FOUNDATION-07：显式不匹配预算的候选归纳

- 针对 FOUNDATION-06 的 exact-fit 脆弱性，新增 `nca/noise_tolerant_induction.py`。
- 在模数余数桶和单阈值桶中，枚举训练中出现过的输出映射；逐条计算 mismatch observation indices，仅保留不匹配数不超过显式预算的候选。
- 允许相同输入出现相互矛盾的多条观察，保留每条观察，不进行静默去重或自动纠错。
- 新增候选枚举总量上限 `max_candidates`，超限 fail closed；未观察桶继续返回 UNKNOWN。
- 新增 `tests/test_noise_tolerant_induction.py`、`experiments/run_cognition_foundation_07.py`、实验档案和专用 CI。
- 关键边界：噪声预算由外部指定；不估计噪声概率、不判定哪条样本错误、不选择赢家。当前为候选保留机制，不是抗噪学习能力结论。


## 2026-12-04 — FOUNDATION-07 显式噪声预算实验结果

- 专用 Push workflow run `47311134715`（exact tested HEAD `6a5e23754381f367f0a877bdd0f77ff7dc838035`）成功：7/7 focused tests 与端到端实验通过。
- 在 1→B、2→A、4→B 的冲突观察上，exact-fit mismatch budget=0 得到 0 个候选；budget=1 得到 6 个竞争候选，每个候选恰有 1 个不匹配观察。
- 不同候选挑战不同观察，整体 mismatch index union 为 [0,1,2]；不能据此判断哪条观察错误。
- 实验断言 modulo-2 候选预测输入 3 为 B，同时明确标记第三条观察 4→B 为 mismatch。
- 结果归档：`experiments/COGNITION-FOUNDATION-07/RESULT-01.md`。
- 本轮仅证明显式 mismatch budget 能保留候选并记录冲突，不是概率噪声模型或自动纠错。没有选择赢家、删除样本或重写标签。


## 2026-12-04 — COGNITION-FOUNDATION-08：证据驱动的候选修订

- 在 NCA-3.0 分支新增 `nca/candidate_revision.py`：候选身份固定绑定 model_version 与 scope；新观察/检验结果作为不可变事件追加；每条事件生成引用上一版的候选修订。
- 匹配预测追加 SUPPORTS，不匹配追加 CHALLENGES；两类证据共存时状态为 CONFLICTED。状态不代表事实真伪或 VERIFIED。
- 事件精确重试幂等，冲突 ID 复用拒绝；快照保存原始 Observation，恢复时确定性重放事件。
- 新增 `tests/test_candidate_revision.py`、`experiments/run_cognition_foundation_08.py`、实验协议档案和独立 workflow。
- 受控实验使用 modulo-2 / threshold-1 两个竞争候选，并安排两条结果使双方均保留支持与挑战证据；不选赢家。
- 本轮仍是进程内追加式账本，不含分布式持久化、并发控制、防篡改、概率噪声模型或现实环境自主探索。CI 结果须以最终文档 HEAD 为准。


## 2026-12-04 — FOUNDATION-08 实验结果

- Exact tested implementation/documentation HEAD：`5c951757eecb6c2afeb62ca046b6dd332e42e75f`。
- 专用 Push run `47314939262`、PR run `47314947323` 均成功；8/8 focused tests 与端到端实验通过。
- 受控评估得到 modulo-2 / threshold-1 两个候选；两条 held-out 结果使每个候选都追加一条 SUPPORTS 与一条 CHALLENGES，最终均为 CONFLICTED；每条历史链长度 3，共 4 个原始观察关联事件；快照恢复一致；未选赢家。
- 结果永久归档：`experiments/COGNITION-FOUNDATION-08/RESULT-01.md`。该夹具验证的是事件与版本链，不是自然数据真值或泛化。
- 全仓库 PR CI run `47314947225` 当时仍在运行（4/84 steps 完成、未见失败）；必须在最终 HEAD 重新核验。


## 2026-12-04 — LEARNING-PROTOCOL-01：通用学习任务协议

- 新增 `nca/learning_protocol.py`，将协议版本/阶段、用户任务目标/范围、原始 Observation 材料分开建模。
- 追加式事件支持 MATERIAL_ATTACHED、STEP_RECORDED、PAUSED、RESUMED、BLOCKED、UNBLOCKED、CLOSED；阶段证据只能引用已附加观察；暂停/阻塞后恢复此前 OPEN/ACTIVE 状态。
- 新增 `tests/test_learning_protocol.py`（10 项）、`experiments/run_learning_protocol_01.py`、专用 CI 和实验档案。
- 该阶段只证明任务编排和事件生命周期，不代表自然语言理解或自主学习；CLOSED 不等于掌握。下一步 LEARNING-CYCLE-01 串接现有认知、假设、测试和候选修订原语。


## 2026-12-04 — LEARNING-PROTOCOL-01 实验结果归档

- 专用 PR workflow run `47316356802` 在实现 HEAD `7951ff03466eb98511052a9067fe12bfa52b02e1` 成功，完整执行专用测试和实验 runner。
- 实验记录一个协议版本、一个用户目标、一份原始材料、5 个调用方提交的阶段事件；暂停后恢复，快照重放一致，任务状态保持 ACTIVE；没有掌握声明。
- 结果：`experiments/LEARNING-PROTOCOL-01/RESULT-01.md`。
- 结果记录时 Push workflow `47316350440` 排队中，全仓库 NCA CI PR run `47316356621` 运行中（3/84 步骤完成、未见失败）。最终 HEAD 的 CI 仍须重新核验。


## 2026-12-04 — NCA-3.0 LEARNING-CYCLE-01 implementation opened

- Reviewed the exact NCA-3.0 branch HEAD and verified that the full NCA CI for the prior HEAD completed successfully (run 47316583372); all dedicated FOUNDATION-02/03/05/06/07/08, lexical, and learning-protocol PR workflows on that HEAD also completed successfully.
- Added a bounded end-to-end cycle joining raw observations, repeated surface-pattern discovery, finite numeric rule induction, discriminating probe generation/ranking, an explicitly injected environment, and append-only candidate revision events.
- The first controlled fixture uses three training observations and a synthetic parity environment. The finite grammar is modulo and single-threshold integer-to-label rules.
- Added focused tests and a dedicated workflow. CI is pending at the initial implementation HEAD; do not claim tests pass until exact-head Push and PR runs complete.
- Known limitations: the grammar/parser/probe interval are fixed by design; environment results are not independently verified; no winner is selected; no neural weights or open-domain language ability; persistent cycle pause/resume is not yet integrated.
- No failed result is erased. Any CI or experiment failure will be archived separately before a correction.


## 2026-12-04 — NCA-3.0 LEARNING-CYCLE-02

- Implemented resumable bounded learning execution with explicit ACTIVE/PAUSED/COMPLETED states.
- Checkpoints preserve task config, execution-provider label, original observations, candidate revision ledger, consumed test IDs, and status. Restore revalidates schema, observation hashes, candidate set, test identities, event counts, and event/test correspondence.
- Environment callbacks are not serialized; callers must explicitly re-inject them on restore.
- Added pause/checkpoint/restore/resume equivalence tests and a controlled parity experiment against an uninterrupted control.
- Validation is pending on the final exact HEAD. This does not establish distributed persistence, tamper resistance, semantic language learning, or autonomous open-domain learning.


## 2026-12-04 — NCA-3.0 LEARNING-CYCLE-03 implementation opened

- Added incremental labelled-material ingestion over the existing finite numeric candidate grammar.
- Original observations and candidate identities are retained. Each new material is compared with all existing candidates; covered predictions append immutable SUPPORTS/CHALLENGES events, while uncovered buckets remain explicit UNKNOWN assessments.
- Newly induced candidate identities are appended rather than replacing prior candidates. Exact duplicate material retry is idempotent; conflicting observation-ID reuse is rejected.
- Checkpoint restore reconstructs the state from original and incremental observations and validates exact deterministic replay of rules, assessments and revision ledger.
- Added focused tests, deterministic synthetic runner, dedicated Push/PR workflow, and permanent experiment records. Validation pending exact final HEAD.
- Strict scope: numeric labels are externally supplied, grammar is designer-defined, and candidate relations do not establish truth or semantic understanding. No winner selection, neural training, open-domain learning or distributed persistence.


## 2026-12-04 — LEARNING-CYCLE-03 incremental material learning

- 新增增量材料接收：新 Observation 追加保存，初始材料不修改。
- 新材料逐一评估既有候选；可预测时追加 SUPPORTS/CHALLENGES，不可预测时记录 UNKNOWN。
- 新映射变化以新候选身份追加，旧候选与修订历史保留；精确重试幂等，ID 内容冲突拒绝。
- 快照恢复使用原始材料顺序确定性重放，并要求完整快照相等。
- 专项测试 7 项。精确 HEAD `07dc1bf3829f3d22b3cc255e6a89fa48b86f39f1` 的 Push run `47339523790`、PR run `47339534103` 均通过。实验输出：初始材料 3 条、新材料 2 条、候选 4 个、修订事件 5 条、评估记录 6 条；3 个旧候选全部保留；快照重放一致；未选赢家、未验证真值。
- 早期失败永久保存在 CI-FAILURE-01 至 CI-FAILURE-04；全量 NCA CI PR run `47339534091` 在本条记录时仍运行中，不能提前宣布全量通过。
- 本实验仍是有限数值规则和外部标签，不代表自然语言理解或开放域自主学习。


## 2026-12-04 — ARTICLE-LEARNING-01 raw article observation opened

- 新增 `nca/article_learning.py`：接收并原样保留文章 Observation；用明确声明的标点/换行启发式切分句子；保留原文 Unicode 字符偏移；对句子观察发现重复表面片段，并把每次出现映射回原文章位置。
- 每个候选保留文章/来源/句子 ID、原文起止位置、句内起止位置、左右上下文和句子哈希；候选状态仍为 CANDIDATE，类型仍是 REPEATED_SURFACE_PATTERN。
- 不使用词典、标签、分词器、外部大模型或语义解析器。重复字符片段不等于词、概念或理解；句子边界只是有限标点启发式。
- 新增专项测试、中文受控实验运行器、独立 CI 和永久实验记录。验证以精确最终 HEAD 的 Push、PR、全量 NCA CI 为准；本条记录时尚未完成。


## 2026-12-04 — ARTICLE-CONTEXT-01 上下文差异实验

- 新增 `nca/article_context.py`：按候选片段的精确左/右局部字符上下文分组，生成确定性上下文 ID；可比较同一候选在新增文章前后的上下文组和出现次数变化。
- 新文章追加后，原有上下文组全部保留；只报告新增/移除的结构组。输出状态明确为 `CONTEXT_VARIATION_ONLY`，解释状态为 `UNDETERMINED`，不推断词义、语义角色、语法、真假或语义差异。
- 新增 6 项专项测试、受控运行器和 `experiments/ARTICLE-CONTEXT-01/` 实验档案。实现 HEAD `d7eaa6da458512d036ed60c14aad98b2ff6f6e29` 的专项 Push run `47342947516` 通过，6/6 测试通过且运行器完成；最终文档 HEAD 的 PR 和全量 NCA CI 尚待确认。
- 受控材料中“苹果”初始出现 4 次、4 个精确上下文组；新增文章后出现 6 次、6 个上下文组，新增 2 组、移除 0 组。这只证明字符上下文差异被保留，不代表完成词义消歧。


## 2026-12-04 — ARTICLE-QUESTION-01 证据关联问题生成

- 新增 `nca/question_generation.py`：当表面候选至少具有两个精确上下文组时，生成有限类型 `CROSS_SOURCE_CONTEXT_REPLICATION` 问题，询问该上下文差异能否在新增独立来源材料中重复出现。问题关联上下文 ID、文章 ID 和来源 ID，状态保持 `UNANSWERED` / `OBSERVATION_ONLY`。
- 新增追加式 `ResearchQuestionLedger`：确定性 ID、重复提交幂等、ID 冲突拒绝、JSON 兼容快照与确定性恢复。
- 新增 6 项专项测试、受控运行器和 `experiments/ARTICLE-QUESTION-01/` 档案。初次 CI 失败 `47344277237` 已保存在 `CI-FAILURE-01.md`，原因是快照元组与 JSON 列表格式不一致；修复单独提交，失败记录保留。
- 该能力只是根据结构差异选择有限问题模板，不是开放式好奇心、语义理解、答案生成、假设归纳或自主实验执行。最终 HEAD CI 状态待验证。


## 2026-12-04 — ARTICLE-QUESTION-VALIDATION-01 新材料验证

- 研究问题现保留精确左右上下文签名，以及上下文 ID、文章和来源溯源信息。
- 新增 `nca/question_validation.py`：用调用方提供的新原始文章检查上下文签名。原问题未出现过的来源中精确匹配记为 `REPLICATED_IN_NEW_SOURCE`；只在原来源中匹配记为 `SAME_SOURCE_ONLY`；未观察到记为 `NOT_OBSERVED`。新上下文另行保留。
- **未观察到绝不等于证伪或反面证据。** 模块不推断词义或事实真假。来源 ID 由调用方提供，并未经过独立身份认证。
- 新增 6 项专项测试和受控运行器，档案位于 `experiments/ARTICLE-QUESTION-VALIDATION-01/`。专项 Push run `47345165612` 通过，12/12 测试及运行器完成：4 个原始上下文组中，1 个在新来源复现，3 个未观察到，另发现 1 个新上下文；没有把缺失当作证伪。最终 PR/全量 NCA CI 待确认。
- CI 失败 `47345070328` 已保存为 `CI-FAILURE-01.md`：测试对上下文长度的预期错误，配置窗口为 2 个字符，测试夹具已另行修正。


## 2026-12-04 — QUESTION-TO-HYPOTHESES-01 question bridge

- 新增 `nca/question_hypothesis_bridge.py`，将 ARTICLE-QUESTION-01 产生的研究问题与既有 Hypothesis / active-testing 模块连接。
- 连接层只接受调用方明确提供的假设、范围、预测和测试提案；校验假设归属同一 question，并复用现有预测覆盖检查与区分性测试排序。
- 返回结果保留 question、candidate、context、source 溯源，并明确标记 `CALLER_SUPPLIED_HYPOTHESES_AND_PREDICTIONS` 与 `PLANNING_ONLY`。
- 受控夹具中的两个假设只区分一个有限材料批次内的精确上下文是否被观察到；批次内 NOT_OBSERVED 不是全局证伪，更不是语义结论。
- 不生成假设、预测或测试，不执行测试，不判断真值，不提升候选知识。新增 5 项专项测试、受控运行器、专项 CI 和永久档案。
- 早先 ARTICLE-QUESTION-VALIDATION-01 的最终 SHA `344f8d2c170475627a91787087608eba249b307f` 已通过全量 NCA PR CI run `47345360972`；这不代表新桥接代码已经通过，须以新代码精确 HEAD 的 Push、PR 和全量 CI 为准。
- 当前阶段仅证明模块连接与输入约束，不声称自主假设生成、语义学习或理解。


### QUESTION-TO-HYPOTHESES-01 验证与失败归档补记

- 初始专项 PR run `47350742325` 失败，原因是缺失预测测试夹具只传入一条预测，提前触发 TestProposal 的最小长度校验；测试却期待后续的 hypothesis-ID 覆盖错误。该失败分类为测试夹具/断言错误，不是桥接模块缺陷，原始日志已归档至 `experiments/QUESTION-TO-HYPOTHESES-01/CI-FAILURE-01.md`。
- 修复后的夹具提供两条预测，但将其中一个预期 ID 替换为未知 ID，因而进入正确的覆盖完整性检查分支。
- 精确代码与档案 HEAD `a6c390148894d42059d1036cd15ec5ef0d714e2d` 的专项 Push run `47350973132` 和 PR run `47350979079` 均通过；6/6 测试通过，运行器输出 2 个调用方假设、2 个调用方测试提案，仅排序出 `batch-01`。运行器明确显示 NCA 未生成假设/预测、未执行测试、未产生语义结论。
- 全量 NCA PR CI run `47350979125` 在本补记时仍运行中，不能提前宣布全量通过。


## 2026-12-04 — QUESTION-TO-HYPOTHESES-02：从上下文观察生成结构假设

- 新增 `nca/structural_hypothesis_generation.py`，从 ResearchQuestion 中的精确局部上下文对生成候选结构规则，不再要求调用方逐条提供候选假设。
- 当前有限规则空间包含 LEFT_TO_RIGHT 和 RIGHT_TO_LEFT 两类局部映射。生成的每条假设均包含稳定 ID、原始 context ID 溯源、明确作用范围和对未来同类局部观察的预测。
- 如果一个锚定上下文在已有观察中对应多个不同结果，则拒绝该功能性规则，并保留冲突上下文 ID；若没有任何规则得到支持，返回 UNKNOWN。未来没有出现锚定上下文也只能是 UNKNOWN，不能当成反证。
- “苹果”受控夹具含 4 个上下文签名，自动产生 4 条结构候选假设，拒绝 2 个存在已观察反例的锚定模式。所有候选保持 CANDIDATE。
- 专项 Push run `47353986257` 和 PR run `47353990847` 均通过，6/6 测试和运行器成功。精确实现 HEAD 为 `7aec8429a11ea2c9c08220f3a1288b56b73ff85c`。
- 全量 NCA PR CI run `47353991098` 在本条目记录时仍运行中。
- 边界：这是从证据中实例化的有限、设计者定义的关系假设空间，不是开放域自主理论形成，也不是语义理解。失败、UNKNOWN 与冲突均需保留。


## 2026-12-04 — QUESTION-TO-HYPOTHESES-03 留出预测与挑战

新增隔离式留出评估器：训练文章只进入 ArticleLearningSession、上下文分析、ResearchQuestion 和结构假设生成；留出文章仅在假设冻结后交给评估器。评估器按精确锚点记录支持、挑战、混合结果或未知，并输出独立多数结果基线。训练/留出来源 ID 重叠直接拒绝。首轮夹具哈希错误作为 CI-FAILURE-01 永久归档，修复版本另行验证。此实验只检验有限字符上下文规则，不声称语义理解或开放域学习。


### QUESTION-TO-HYPOTHESES-03 — baseline methodology audit

A post-run audit found that the initial majority baseline was calculated from held-out outcomes, making it retrospective rather than a valid predictive baseline. The original RESULT-02 remains unchanged as historical evidence, but its majority figures are explicitly disqualified as a fair train/test comparison. The corrected implementation freezes majority outcomes from training context signatures and evaluates those fixed predictions on held-out observations. A regression test verifies that changing held-out material cannot change the baseline prediction. See RESULT-03.


### QUESTION-TO-HYPOTHESES-04 — 跨表达形式稳健性诊断

新增独立诊断，训练假设先冻结，再对完全相同表达、标点插入、空格插入和邻接修饰语四种留出表达进行评估。该实验只测量当前精确字符上下文语法的表面敏感性；当锚点变化而无法匹配时，必须返回 UNKNOWN，不得将其解释成语义挑战或语义迁移。测试与运行器位于 `tests/test_question_to_hypotheses_04.py` 和 `experiments/run_question_to_hypotheses_04.py`。

### QUESTION-TO-HYPOTHESES-03 — 训练期多数基线审计修正

后续审计发现早期 RESULT-02 的多数统计直接使用留出结果，属于事后描述而非训练期预测基线。历史结果不覆盖，新增 RESULT-03 并修正实现：多数输出从训练上下文签名计算并冻结，留出评估只能读取该值。回归测试保证替换留出材料不会改变基线预测。专项 Push `47359122223` 和 PR `47359130265` 成功；全量 NCA CI `47359130046` 仍在运行。


### QUESTION-TO-HYPOTHESES-04 — RESULT-01

跨表达稳健性诊断结果已归档。4 个冻结结构假设在原样表达上产生 2 SUPPORTS、2 UNKNOWN；标点变化和空格变化均为 4 UNKNOWN；增加修饰语后为 1 CHALLENGES、3 UNKNOWN。初始过严测试预期以 CI-FAILURE-01 保存。修正后的专项 Push `47359912523` 与 PR `47359919968` 成功，5/5 测试及诊断运行器通过。全量 NCA CI `47359919917` 当时仍运行中。该结果明确显示精确字符锚点的表面敏感性，不构成语义迁移证据。


## 2026-12-04 — LEXICON-02 data gate CI-FAILURE-01

- 首次专项 Push run 47363222451：12 项测试中 11 项通过，1 项失败。
- 失败测试错误地期望留出上下文模板族为 4；生成器每个概念生成 3 条留出观察，实际模板族数量为 3。
- 分类：测试断言计数错误，不是生成器/评估器缺陷。原始失败已归档至 experiments/NCA-3.0-LEXICON-02/CI-FAILURE-01.md。
- 修复只调整测试预期；没有更改生成器、评估器或研究假设。修复后的精确 HEAD CI 待确认。


### LEXICON-02 DATA-GATE-RESULT-01 — 修复后验证

- 测试代码精确提交 8095f3acee53a3a7586f81f02ee871375021dfac 的专项 Push workflow #47363392322 成功；12/12 测试通过，独立 runner 成功。
- 训练 16 条、留出 12 条；训练/留出观察 ID 和上下文模板族均无交集。payload 白名单和 canary 探针通过。
- 训练/留出 payload SHA-256 分别为 3787c3d4328a05f07913ac23dfcca6c39b8c5fd7fd0e16242557111144fbe7b3 与 fa07c5d798f733cf1ec708cf268d28748fc39964d3949aa5e1a85bf9361af953。
- 空预测 F1=0 是接口 smoke 的预期值，不是模型性能。当前只验证 fixture/evaluator 边界；没有实现学习器，没有学习能力结论。
- 首次失败 47363222451 已永久归档；后续修正的测试代码通过。


## LEXICON-02 — evaluator process isolation prototype

- Added dedicated evaluator worker and trusted harness. Gold records travel through a dedicated inherited pipe; predictions travel through stdin; only aggregate metrics return over stdout.
- Added process-boundary tests and switched the deterministic data gate to the worker process.
- This is not an OS sandbox; same-UID malicious code is not contained. No learner process is implemented.
- Exact-head CI pending. Do not begin segmentation learner until this gate is verified and the learner process contract is separately tested.


## LEXICON-02 — PROCESS-GATE-RESULT-01

- Exact tested commit 130f40ab2cc466d4951b94fb97963a37f40eacec; dedicated workflow #47373066224 SUCCESS, 17/17 tests passed, runner all_passed=true.
- Independent Python evaluator worker receives gold only over a dedicated inherited pipe; predictions enter via stdin; aggregate-only metrics return via stdout.
- Initial process-test failures are retained in PROCESS-CI-FAILURE-01.md; only assertions were corrected.
- This proves the trusted harness/worker protocol, not OS-level hostile-code isolation. No learner process or learning capability is tested.


## LEXICON-02 — LEARNER-PROCESS-GATE-RESULT-01

- Exact tested commit 5b556b86ab157e7cf6aba4a854a5d1e9aa8af587; workflow #47373456286 SUCCESS, 21/21 tests passed, runner all_passed=true.
- Learner protocol probe receives only raw train and unlabeled held-out observations; public schema passed and no extra inherited file descriptors were detected.
- Probe is explicitly a no-learning stub returning empty predictions. No autonomous learning capability has been tested.
- Evaluator process starts only after probe exit and receives gold over its own pipe. This is process/API separation, not same-UID OS sandboxing.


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


## SEGMENTATION-03 Candidate Hypothesis Store — Integration Gate 01 (2026-12-05)

- Added `nca/segmentation03_hypotheses.py` and `tests/test_segmentation03_hypotheses.py`.
- The store connects candidate hypotheses to the occurrence-scoped feedback ledger. Candidate identity, raw surface, occurrence coordinates, and discovery evidence IDs remain attached. Overlapping/nested candidate hypotheses are retained rather than projected into a single segmentation.
- Feedback must target a registered occurrence. A local rejection does not delete the candidate or discovery evidence. Same surface supported in one occurrence and rejected in another aggregates to CONTEXT_DEPENDENT; opposite judgments at the same occurrence remain CONFLICT; UNSURE remains UNKNOWN.
- Snapshot/restore retains candidate inventory, overlaps, discovery evidence, and complete feedback history. Restore rejects feedback referencing an unregistered candidate span.
- Permanent report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-HYPOTHESIS-STORE-GATE-01.md`.
- Exact workflow: run `47478138246`, job `145542376203`, tested commit `6b0114247a3a66f7fd6b602d0467204843ce0aed`; 49/49 tests passed. Existing three-way fixture, frozen baselines, candidate diagnostics, and candidate inventory gate also passed.
- Scope: protocol integration only. No autonomous learner, natural-language segmentation, lexical grounding, semantic transfer, or cognitive-core integration is demonstrated. Final-heldout remains sealed.
- Next: specify a learner-facing proposal contract with public raw observations as input and evidence-backed, overlap-preserving candidate occurrence hypotheses as output. Validate/replay only on train/validation before freezing the contract.


## SEGMENTATION-03 Learner Proposal Contract v1 — Gate 01 (2026-12-05)

- Added `nca/segmentation03_proposal.py` and `tests/test_segmentation03_proposal.py`.
- Proposal input binding uses canonical SHA-256 over sorted public observation ID/raw-text rows. The learner output includes schema version, learner/run IDs, input digest, candidates, and evidence.
- Candidate occurrences carry exact source spans and evidence IDs. Evidence records carry bounded kind plus exact public source spans. Overlapping/nested hypotheses are preserved; empty candidates/evidence are a legal abstention.
- The validator rejects unrecognized top-level/record fields, stale digest, unknown observation IDs, invalid spans, source/surface mismatch, duplicate candidate/evidence/occurrence IDs, unsupported evidence kinds, and missing/duplicate evidence references.
- Validated proposals can be ingested into the hypothesis store. This is a protocol layer; it does not decide candidate correctness.
- Permanent report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-PROPOSAL-CONTRACT-GATE-01.md`.
- Exact workflow: run `47483316912`, job `145559076001`, tested commit `e9a57f8c5412ff247384dc88155b0a66d17e507a`; 60/60 tests passed, and existing fixture/baseline/diagnostic/inventory steps succeeded.
- Limits: no actual learner is connected, and a structurally valid proposal can still be linguistically wrong. No autonomous discovery, segmentation, lexical grounding, or semantic transfer is demonstrated. Final-heldout remains sealed.
- Next: implement a process adapter with public training-only input, one JSON proposal output, digest validation, and hypothesis-store ingestion. Test it first with an explicit no-learning probe. The probe is a boundary test, not a learner.


## 2026-12-05 — SEGMENTATION-03 learner process boundary

Added a separate-process proposal runner, public-input allowlist payload, input digest binding, JSON/proposal validation, timeout and process-failure handling, and an empty-proposal protocol probe. Added six process-boundary tests and registered them in the SEGMENTATION-02/03 workflow. This establishes an execution boundary only; it is not an OS sandbox and is not an autonomous learner. CI result is pending/unverified and must not be reported as passing. Details: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-LEARNER-PROCESS-GATE-01.md`.


## 2026-12-05 — First SEGMENTATION-03 raw-text proposer

Implemented the first executable candidate proposer. It receives only public raw observations, enumerates recurrent substrings, ranks by simple occurrence and left/right context diversity, preserves overlapping candidates, and emits stable occurrence evidence IDs with an input digest. Added subprocess worker, unit tests, process-contract integration test, and a validation-only runner. This is a statistical substring method; it does not infer meaning, syntax, or concepts. CI run lookup did not yield a matching workflow run, so the gate is recorded as unverified rather than passing. Final-heldout remains sealed. Details: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-RAW-PROPOSER-GATE-01.md`.


## 2026-12-05 — SEGMENTATION-03 raw-text proposer validation

The first matching CI run failed because the integration test's sample observations all gave `山海风` the same left context, contrary to the proposer's minimum context-diversity threshold. The failure is preserved in `SEGMENTATION-03-RAW-PROPOSER-CI-FAILURE-01.md` (run 47489650352, 71/72). A test-data-only correction supplied three distinct left contexts; corrected run 47489653765 passed 72/72 tests and completed the train-only proposer/validation-inventory runner. No algorithm threshold was changed.

The proposer produced 14 candidate types and 165 occurrence/evidence records. Validation inventory scored 8 TP, 6 FP, 0 FN (P=0.571, R=1.000, F1=0.727), tying the frozen candidate-discovery-01 inventory baseline. This is a process-integrated statistical substring baseline, not occurrence segmentation, word-meaning learning, or semantic understanding. Final-heldout remains sealed. Next research step: an occurrence-level feedback/revision loop with append-only evidence and conflict preservation.


## 2026-12-05 — SEGMENTATION-03 occurrence-scoped revision cycle

Added an append-only, hash-chained revision journal over the existing candidate hypothesis store. Each revision binds one explicit feedback event to one exact occurrence, records before/after status and state digests, and can be replayed with tamper detection. Controlled experiment used three public synthetic observations: the same surface became CONTEXT_DEPENDENT across two occurrences; contradictory feedback on one occurrence became CONFLICT; snapshot replay was identical. Exact workflow 47493302109 / job 145590686825 passed 79/79 tests and all experiment steps. This proves evidence-state revision and replay only, not autonomous feedback, linguistic segmentation, or semantic learning. Final-heldout remains sealed.

Next research question: define a separate occurrence decision layer that can retain multiple overlapping hypotheses and return local support, conflict, or UNKNOWN without turning one occurrence's feedback into a global lexical rule.


## 2026-12-05 — SEGMENTATION-03 occurrence decision protocol

Added a local decision engine over overlapping candidate occurrences. It preserves each candidate and distinguishes UNKNOWN, supported-with-unresolved-alternatives, supported-local, multiple-supported, conflict, and no-supported-candidate. Controlled runner verified no global surface promotion and no same-surface cross-context feedback leakage. Workflow 47493687713 / job 145591879042 succeeded. This tests decision semantics over explicit synthetic feedback only; no autonomous learning or semantic understanding is established. Final-heldout remains sealed.

Next: investigate interaction-derived evidence rather than adding more hand-authored decision states. The system should generate a question or prediction from observed contrasts, receive an answer, and append that as evidence while keeping the answer out of the learner's prior knowledge.


## 2026-12-05 — SEGMENTATION-03 inquiry and teacher-response protocol

Added an append-only inquiry/response protocol. An inquiry binds a candidate occurrence, exact source span, local evidence IDs, response alternatives, sequence, and digest. A teacher response cannot be submitted before the inquiry is committed and cannot select a different occurrence; it is converted into the existing occurrence feedback event and appended through the existing hash-chained revision journal. Added tests for exact-occurrence scoping, cross-context isolation, conflict, UNSURE, malformed IDs/spans/evidence, response ordering, and snapshot tamper checks, plus a synthetic runner. CI is pending exact run inspection. This is an interaction protocol only: no adaptive inquiry policy, autonomous semantic learning, or lexical grounding is established. Final-heldout remains sealed.

CI verification: workflow 47494281646 / job 145593771618 / tested commit `bd25a626abb192cfa389cae157c5a3236afcbe26` succeeded with 97/97 tests. The synthetic runner verified inquiry commitment before answer, inquiry digest binding, local support only on the addressed occurrence, no update to the same surface in another context, and identical snapshot replay. Final-heldout was not accessed.


## 2026-12-05 — SEGMENTATION-03 deterministic inquiry selection baseline

Added a maximum-overlap policy that chooses an unresolved occurrence with the greatest number of overlapping candidate hypotheses, requires local evidence, and abstains when no useful question can be grounded. Ties are deterministic by opaque observation ID and span, independent of insertion order. Added adversarial tests and a controlled ASK/ABSTAIN runner. CI is pending exact workflow inspection. This policy selects where to ask; it does not establish question usefulness or semantic learning. Final-heldout remains sealed.

## 2026-12-05 — SEGMENTATION-03 inquiry effect comparison

Added a controlled comparison of no-inquiry versus one maximum-overlap inquiry followed by one synthetic teacher answer. CI [47502983469](https://github.com/xinghunbuxiu/nca/actions/runs/47502983469), job `145620943932`, succeeded with 109/109 tests. No-inquiry uncertainty burden remained 3→3; one inquiry plus `UNIT_HERE` feedback reduced non-decisive candidate occurrences 3→2 (33.33% on this tiny fixture). `UNSURE` did not reduce uncertainty; contradictory feedback remained conflict and was not counted as resolution. The larger region still had two unresolved alternatives. This only demonstrates local evidence ingestion, not question semantic quality or autonomous learning. Final-heldout was not accessed.

## 2026-12-05 — SEGMENTATION-03 multi-turn inquiry loop

Added a repeated maximum-overlap inquiry experiment. Workflow [47503170989](https://github.com/xinghunbuxiu/nca/actions/runs/47503170989), job `145621527255`, passed 112/112 tests. In the controlled three-candidate fixture, the selector asked the three occurrences in deterministic order; after three synthetic teacher responses the local decision reached `SUPPORTED_LOCAL`, while no-inquiry remained UNKNOWN. The policy abstained after all candidates were decisive. This is only a synthetic evidence-update loop; the teacher answer map resides in the same runner process, not an OS-isolated trusted service. It does not prove autonomous semantic learning or question quality. Final-heldout remains sealed.

## 2026-12-05 — repeat inquiry bug discovered and correction submitted

A new adversarial test exposed that the maximum-overlap selector could repeat an inquiry for the same exact candidate occurrence, including after an `UNSURE` response or while the first inquiry remained pending. CI run [47503390197](https://github.com/xinghunbuxiu/nca/actions/runs/47503390197) failed with three TypeErrors because the selector had no prior-inquiry parameter. The failure was archived permanently. The selector now accepts prior inquiry history, skips exact occurrences already asked, and abstains when all unresolved occurrences have already been queried. The multi-turn loop passes inquiry history. Corrected CI is pending.


## 2026-12-05 — repeat-inquiry guard verified

The corrected SEGMENTATION-02/03 workflow passed on PR run [47503551878](https://github.com/xinghunbuxiu/nca/actions/runs/47503551878), job `145622691436`, and Push run [47503548242](https://github.com/xinghunbuxiu/nca/actions/runs/47503548242). The focused suite ran 115 tests, all passed. Exact-occurrence repeat suppression now covers pending inquiries and prior `UNSURE` answers; when every unresolved occurrence has already been asked, the policy returns `ALL_UNRESOLVED_OCCURRENCES_ALREADY_ASKED`. The initial failure remains archived. This is protocol correctness, not question-quality or language-learning evidence. Final-heldout was not accessed.

## 2026-12-05 — contrastive inquiry experiment designed

Frozen `SEGMENTATION-03-DISCRIMINATING-INQUIRY-DESIGN-01.md`. The next comparison is S0 no inquiry, S1 candidate-local binary inquiry, and S2 contrastive segmentation inquiry over registered alternatives. S2 must not invent candidates or boundaries; all alternatives must be backed by occurrence evidence, and incomplete alternatives require abstention. Evaluation separates discrimination accuracy, interaction cost, uncertainty reduction, unnecessary inquiries, abstention, cross-context contamination, and false certainty after UNSURE/conflict. Teacher labels remain evaluator-only and final-heldout stays sealed. This is a design gate, not an implemented or validated learner.


## 2026-12-05 — SEGMENTATION-03 contrastive inquiry protocol

Implemented a separate contrastive inquiry protocol without modifying the original binary inquiry path. Each alternative must tile the exact queried region using registered candidate occurrences; every span must cite evidence from that exact occurrence, and the alternatives collectively account for all registered candidates overlapping the region. The protocol rejects invented spans, incomplete tilings, omitted registered candidates, and unsupported evidence. A teacher response can select a listed alternative, choose NONE_OF_THE_ABOVE, or answer UNSURE; local occurrence feedback is appended through the existing revision journal. Contradictory responses remain CONFLICT, and another observation with the same surface is unaffected. Snapshot replay and digest binding are covered.

The first run [47505525296](https://github.com/xinghunbuxiu/nca/actions/runs/47505525296) failed one of 125 tests because the test expected a tiling error after supplying an unregistered span; the implementation correctly rejected the unregistered span first. The failure was preserved, and the test was split into unregistered-span and omitted-registered-candidate cases. Corrected Push [47505695137](https://github.com/xinghunbuxiu/nca/actions/runs/47505695137), job `145629339847`, and PR [47505698723](https://github.com/xinghunbuxiu/nca/actions/runs/47505698723), job `145629351696`, both passed 126/126 tests; all 17 workflow steps completed.

The controlled runner produced two grounded alternatives and three grounded spans. Region state moved UNKNOWN → SUPPORTED_LOCAL after one synthetic teacher selection, with one candidate supported and two rejected; digest binding and checkpoint replay were identical. This only validates protocol behavior. It does not show that the contrastive question is naturally useful or that S2 outperforms S1; the contrastive answer carries more information than a binary answer. Final-heldout was not accessed.

Next: build a validation-only fixture with complete/incomplete candidate inventories and compare S0/S1/S2 using information-aware scoring. Incomplete candidate inventory must lead to abstention. Final-heldout remains sealed.


## 2026-12-05 — information-aware inquiry metric layer

Added a strategy-neutral metric layer before implementing the S0/S1/S2 validation comparison. It reports prior and posterior entropy, uncertainty reduction in bits, minimum answer capacity from option count, accuracy, coverage, selective accuracy, abstention, false certainty, and inquiry count separately. The synthetic sanity runner holds posterior resolution and accuracy constant while changing answer interface capacity from 1 bit (two options) to 2 bits (four options), showing that option capacity must not be misreported as observed information gain. Tests and the runner were added to the SEGMENTATION-02/03 workflow. Exact-HEAD Push run [47508461011](https://github.com/xinghunbuxiu/nca/actions/runs/47508461011) was queued at recording time; status pending inspection. This is metric bookkeeping only, not a real strategy comparison or learner result. Final-heldout remains sealed. Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-METRICS-GATE-01.md`.


### 2026-12-05 — information-aware inquiry metrics verified

Push [47508461011](https://github.com/xinghunbuxiu/nca/actions/runs/47508461011), job `145638018961`, succeeded with **131/131 tests**; PR run [47508464005](https://github.com/xinghunbuxiu/nca/actions/runs/47508464005), job `145638028168`, also succeeded. All 18 workflow experiment steps completed. The five new tests cover entropy and answer capacity, information-vs-capacity separation, abstention, false certainty, and invalid input. The synthetic sanity runner reports 1 bit vs 2 bits of answer capacity for two-option/four-option interfaces while keeping posterior uncertainty reduction equal at 1 bit. This validates metric bookkeeping only. No strategy comparison or autonomous learning claim is made. Final-heldout remains sealed. Report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-INQUIRY-METRICS-GATE-01.md`.


### 2026-12-05 — SEGMENTATION-04 validation fixture and review correction

Created five synthetic validation cases for ambiguity, context-dependent same-surface segmentation, unique segmentation, and incomplete candidate inventory. Public payload is limited to opaque IDs, raw text, candidate occurrences, and evidence. The initial fixture gate passed 137/137 tests; after adding a separate evaluator worker with gold on an inherited pipe and aggregate-only output, the process-isolated gate passed 138/138. A subsequent manual review caught a fixture defect: the purported incomplete inventory included a full-span candidate, so the intended gap was not real. Preserved the earlier result and correction in `SEGMENTATION-04-FIXTURE-REVIEW-CORRECTION-01.md`; removed the full-span candidate and added a test asserting the missing character is uncovered. Corrected exact-HEAD run [47511965900](https://github.com/xinghunbuxiu/nca/actions/runs/47511965900), job `145649078829`, succeeded with **138/138 tests** and all 19 workflow steps. The all-abstain baseline only achieves 1/5 by correctly abstaining on the incomplete case and solves none of the complete cases. No S0/S1/S2 comparison or learner result is claimed; final-heldout remains sealed.


## 2026-12-05 — SEGMENTATION-04 S0/S1/S2 comparison protocol frozen

Added `SEGMENTATION-04-S0-S1-S2-COMPARISON-DESIGN-01.md`. The protocol freezes S0 no-inquiry abstention, S1 occurrence-local binary inquiry, and S2 evidence-grounded contrastive inquiry. The first response source will be a deterministic synthetic oracle isolated from strategy processes; it must be described as protocol simulation, not natural teacher evidence. The design separates question count, answer capacity, and realized posterior uncertainty reduction, and forbids the evaluator from creating favorable posteriors for strategies. It requires correct abstention on incomplete inventory, preservation of multiple valid segmentations/UNSURE/CONFLICT, and zero cross-context transfer. Five synthetic cases are not enough to select a winner. Implementation and CI remain pending; final-heldout remains sealed.


## 2026-12-05 — SEGMENTATION-04 S0/S1/S2 decision strategies

Implemented public-payload-only decision functions for S0 no inquiry, S1 occurrence-local binary responses, and S2 contrastive selection among registered complete tilings. S1 commits only when exactly one fully YES-supported tiling remains; multiple tilings stay unresolved, and UNSURE is not converted to NO. S2 cannot invent boundaries and abstains when the inventory has no complete tiling. Added nine tests for gaps, ambiguity, listed alternatives, UNSURE, context isolation, and span integrity. PR workflow [47513007634](https://github.com/xinghunbuxiu/nca/actions/runs/47513007634), job `145652324022`, passed **147/147 tests**. This validates the decision layer only; responses are injected fixtures, not natural teacher behavior. No isolated oracle or fair S0/S1/S2 performance comparison has run. No winner is selected; final-heldout remains sealed. Report: `SEGMENTATION-04-S0-S1-S2-STRATEGY-GATE-01.md`.


## 2026-12-05 — SEGMENTATION-04 isolated synthetic oracle and S0/S1/S2 comparison

Added a process-isolated deterministic oracle, narrow inquiry/response adapter, coordinator, and regression tests. The first process/test pass concealed a semantic defect: hidden JSON span lists were compared with candidate tuples, causing S1 to emit 13 NO and 2 UNSURE responses with no YES. This failure is permanently recorded in SEGMENTATION-04-SYNTHETIC-ORACLE-FAILURE-01.md. The worker now normalizes hidden spans to tuples; tests assert known accepted exact occurrences receive YES and rejected candidates receive NO.

Corrected exact-head Push [47514952713](https://github.com/xinghunbuxiu/nca/actions/runs/47514952713) and PR [47514956619](https://github.com/xinghunbuxiu/nca/actions/runs/47514956619) both passed **151/151 tests**. On the same five validation cases, S0 scored 1/5, S1 4/5, and S2 4/5; both inquiry strategies had zero false certainty and 75% coverage of complete-inventory cases. S1 asked 15 candidate-local questions (23.774 offered-capacity bits); S2 asked 4 contrastive questions (7.585 offered-capacity bits). These are not realized information-gain measurements. No winner is declared; five cases and an idealized synthetic oracle are insufficient. No natural teacher, autonomous language learning, or final-heldout evaluation occurred. Detailed report: SEGMENTATION-04-S0-S1-S2-SYNTHETIC-ORACLE-GATE-01.md.


## 2026-12-05 — SEGMENTATION-05 source-noise and disagreement stress

Added a source-aware audit over exact occurrence feedback. It distinguishes single-source support/rejection, multi-source agreement, conflict, unknown/UNSURE, and unreviewed states. Repeated answers by one source do not count as independent corroboration. Agreement from different source IDs is recorded as multi-source support but is not promoted to truth; support/rejection disagreement remains CONFLICT. Evidence does not transfer across identical surfaces in different observations.

Seven tests and a controlled five-scenario runner passed on exact HEAD b91e9473d96c0ae5598daf9dfffb9098f5acc921: Push [47522394878](https://github.com/xinghunbuxiu/nca/actions/runs/47522394878), job 145681416751, and PR [47522398893](https://github.com/xinghunbuxiu/nca/actions/runs/47522398893), job 145681429946, both SUCCESS, **158/158 tests passed**. The experiment exposes a key limit: one confidently wrong source is indistinguishable from a correct one without independent calibration evidence. Source IDs are not proof of statistical independence; no reliability learning or posterior is claimed. Report: SEGMENTATION-05-SOURCE-NOISE-STRESS-GATE-01.md. Next work must isolate adjudicated calibration data from unlabelled target data and explicitly handle source correlation; final-heldout remains sealed.


### 2026-12-05 — SEGMENTATION-06 source reliability calibration implementation

Implemented a calibration-only per-source Beta-Binomial estimator. The estimator consumes only explicitly adjudicated `CalibrationRecord` values and an explicit source-to-correlation-group registry; it has no target-response input. With Beta(1,1), two correct and one incorrect answers produce Beta(3,2) and posterior mean 0.6. Zero calibration samples retain the prior and are labelled UNCALIBRATED. Posterior variance and a clipped normal-approximation 95% uncertainty band are reported; the latter is explicitly not an exact credible interval. Shared correlation groups are surfaced so sources cannot silently be multiplied as independent likelihoods; distinct groups do not prove independence. Eight tests and a deterministic runner were added and wired into the existing SEGMENTATION workflow. CI verification is pending. This is not a target posterior aggregator, OS-level calibration/target isolation boundary, source-drift model, or linguistic learner. No final-heldout data was accessed. Report: SEGMENTATION-06-SOURCE-RELIABILITY-CALIBRATION-GATE-01.md.


### 2026-12-05 — SEGMENTATION-06 exact-head CI verified

Exact code/test HEAD `f371ed2edf15fc19925698d5ccc11cdc233e609d`: Push [47525359636](https://github.com/xinghunbuxiu/nca/actions/runs/47525359636), job 145690620458, SUCCESS; PR [47525363687](https://github.com/xinghunbuxiu/nca/actions/runs/47525363687), job 145690632060, SUCCESS with **166/166 tests passed**. All 22 workflow steps completed. The eight SEGMENTATION-06 tests and calibration sanity runner passed. The gate remains limited to calibration estimator correctness; it does not establish secure label isolation, target posterior inference, source stationarity, or autonomous learning. Final-heldout remains sealed. Report: SEGMENTATION-06-SOURCE-RELIABILITY-CALIBRATION-GATE-01.md.


### 2026-12-05 — SEGMENTATION-07 calibration/target process isolation implementation

Added two strict-schema subprocess workers and a trusted orchestration harness. The calibration worker alone receives adjudicated calibration records. The target worker receives unlabelled target observations plus only the reduced source-reliability summary; calibration record IDs and labels are not forwarded. Target payloads reject extra hidden fields. Calibration and target IDs and context-family IDs are checked for disjointness. Conflicting source responses remain CONFLICT, UNSURE remains UNKNOWN, and no majority vote or posterior target decision is made. Eight tests and a deterministic runner were added and wired into the SEGMENTATION workflow. This is subprocess/API separation, not an OS sandbox; the orchestrator remains trusted. CI verification pending; final-heldout remains sealed. Report: SEGMENTATION-07-CALIBRATION-TARGET-PROCESS-ISOLATION-GATE-01.md.


### 2026-12-05 — SEGMENTATION-07 exact-head CI verified

Exact code/test HEAD `ab60bac2e1b22c318d2c213d953607db1e13cc75`: Push [47535411566](https://github.com/xinghunbuxiu/nca/actions/runs/47535411566), job 145721600010, SUCCESS, **175/175 tests passed**; PR [47535415955](https://github.com/xinghunbuxiu/nca/actions/runs/47535415955), job 145721614307, SUCCESS, **175/175 tests passed**. Both completed all 23 workflow steps. Boundary audit confirmed disjoint calibration/target IDs and context families, and no calibration or target labels in the target process payload. The synthetic target stream preserved one CONFLICT and one UNKNOWN. This remains process/API separation, not an OS sandbox or autonomous target inference. Final-heldout remains sealed. Report: SEGMENTATION-07-CALIBRATION-TARGET-PROCESS-ISOLATION-GATE-01.md.


### 2026-12-05 — SEGMENTATION-08 calibration transfer and source drift audit

Added a distinct evaluator subprocess to compare calibration estimates with retrospective target accuracy using private target gold. The calibration and target subprocess contracts from SEGMENTATION-07 remain unchanged; target gold is passed only to the evaluator. The evaluator returns aggregate per-source counts, empirical target accuracy, calibration-to-target gap, and a coarse status, never per-example correctness or target gold. Fewer than five target answers trigger INSUFFICIENT_TARGET_SAMPLE; a 0.20 discrepancy is a descriptive diagnostic threshold, not a statistical significance test.

Seven tests and a synthetic runner cover stable, degraded, and improved source profiles, small-sample caution, aggregate-only output, target-gold isolation, calibration posterior immutability, correlation warnings, and disjoint calibration/target IDs and contexts. CI wiring is updated; exact-head verification pending.

Scientific limit: target correctness drift is not identifiable from unlabelled response distributions alone. A changed response distribution can reflect task/context mix or ambiguity rather than source reliability. The retrospective evaluator can see discrepancy only because it receives independently adjudicated target gold. This is not unsupervised drift detection, online source trust adaptation, or autonomous language learning. Process/API separation is not an OS sandbox; final-heldout remains sealed. Report: SEGMENTATION-08-CALIBRATION-TRANSFER-DRIFT-AUDIT-01.md.


### 2026-12-05 — SEGMENTATION-08 adapter correction and exact-head verification

The first CI run failed 8/183 tests because the coordinator passed the complete target-worker observation object into the evaluator, whose strict allowlist accepted only target_id and response_pattern. Archived the failure in SEGMENTATION-08-CI-FAILURE-01.md and corrected the adapter to project only those two fields. Corrected PR workflow [47537437214](https://github.com/xinghunbuxiu/nca/actions/runs/47537437214), job 145727908122, passed **183/183 tests** and all 24 workflow steps.

The six-case synthetic runner reports stable source calibration mean 0.833 vs target accuracy 1.000 (gap +0.167); degraded 0.917 vs 0.500 (gap -0.417); improved 0.250 vs 1.000 (gap +0.750). These are descriptive results from six target cases per source, not statistically conclusive estimates. The low-sample test correctly warns at three answers. Target gold remained evaluator-only and aggregate output omitted per-example correctness. No final-heldout data was accessed. No unsupervised drift detection or autonomous learning claim is made.


### 2026-12-05 — SEGMENTATION-09 budgeted blind adjudication policy

Implemented a deterministic query-triage baseline for choosing which target observations should receive scarce independent adjudication. The score sums four bounded, equal-weight components: determinate-source disagreement, UNSURE fraction, mean posterior standard deviation across distinct correlation groups, and uncalibrated-source fraction. It enforces a query budget, one query per context by default, skips already-adjudicated/pending observations, and uses stable ID tie-breaking.

The independent adjudicator receives only the raw expression, target ID, and neutral task prompt; source identities, responses, reliability estimates, ranking scores, and reason codes are withheld. Nine tests cover priority behavior, correlation-group deduplication, blind packet contents, budget/context diversity, repeat suppression, deterministic ties, and invalid inputs. CI wiring includes the tests and synthetic runner; exact-head verification pending.

Scientific limit: this is an explicit heuristic, not an expected-information-gain calculation, probability of error, learned query policy, or proof that selected samples maximize calibration improvement. This stage does not ingest adjudication answers or update source reliability. Final-heldout remains sealed. Report: SEGMENTATION-09-BUDGETED-BLIND-ADJUDICATION-POLICY-01.md.


### 2026-12-05 — SEGMENTATION-09 exact-head CI verification

The SEGMENTATION-09 policy and synthetic runner passed exact-head Push [47539294987](https://github.com/xinghunbuxiu/nca/actions/runs/47539294987) and PR [47539300946](https://github.com/xinghunbuxiu/nca/actions/runs/47539300946), both **192/192 tests**. Budget-2 runner selected obs-02 and obs-03 based on disagreement, UNSURE responses, calibration uncertainty, and uncalibrated-source presence. Adjudicator packets contained raw text, target ID, and neutral prompt only.

The first workflow wiring edit duplicated the YAML body and generated a failed no-job run. It is archived in SEGMENTATION-09-CI-FAILURE-01.md; the workflow was reconstructed and corrected runs passed. No human adjudication or posterior update has occurred. The gate establishes a deterministic query-selection baseline only, not optimal information gain or learned source trust. Final-heldout remains sealed.


A follow-up integration audit found and corrected a schema mismatch: SEGMENTATION-07 response-pattern entries include calibration_status. SEGMENTATION-09 now validates that field when present and offers a strict adapter that joins raw public text to target-worker response patterns by exact IDs and context. End-to-end integration is covered by a new test. PR workflow [47539547859](https://github.com/xinghunbuxiu/nca/actions/runs/47539547859) passed **193/193 tests**; Push [47539543268](https://github.com/xinghunbuxiu/nca/actions/runs/47539543268) completed the test and runner steps successfully. No human adjudication was performed and no source posterior was changed.


### 2026-12-05 — SEGMENTATION-10 append-only adjudication ledger

Added canonical inquiry manifests and hash-chained adjudication events bound to the exact SEGMENTATION-09 inquiry digest. Repeated answers from one adjudicator are rejected; distinct-adjudicator disagreement remains CONFLICT; UNSURE remains UNKNOWN; multi-adjudicator agreement is not truth; single adjudication is not verified gold. The ledger is append-only and tamper-evident.

Nine tests and the synthetic runner passed Push [47539895811](https://github.com/xinghunbuxiu/nca/actions/runs/47539895811) and PR [47539899825](https://github.com/xinghunbuxiu/nca/actions/runs/47539899825), both **202/202 tests**. Runner appended three synthetic events, preserved a reviewer conflict and an UNSURE state, and validated the hash chain. No source posterior was updated and no real human feedback or final-heldout data was used. Adjudicator competence remains unverified; these events are evidence, not trusted gold.


### 2026-12-06 — SEGMENTATION-11 adjudicator qualification design

Opened a design-only protocol for qualifying adjudicators and promoting SEGMENTATION-10 ledger events into scoped adjudicated references. The protocol distinguishes unverified responses, qualified responses, adjudicated references, conflicts, and unknowns; it explicitly rejects reviewer-count or agreement-as-truth shortcuts. It specifies isolated qualification/reference data, blinded review, task-version-scoped qualification, class-wise metrics, ambiguity preservation, false-certainty measurement, uncertainty intervals, pre-registered thresholds, append-only promotion events, and leakage tests.

No implementation, CI PASS, real human feedback, source calibration update, or final-heldout access is claimed. Next step is protocol review for circularity/leakage before implementing an isolated evaluator. SEGMENTATION-10 ledger semantics remain unchanged.


### 2026-12-06 — SEGMENTATION-11 reference root-of-trust review

Reviewed the initial adjudicator-qualification design and identified a circularity risk: a reference panel prepares the qualification key, and candidate adjudicators are then qualified by agreement with that panel, while the panel's own competence and independence have no independently established trust root. Preserved the review in `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-REFERENCE-ROOT-OF-TRUST-REVIEW-01.md`; the original design and SEGMENTATION-10 ledger remain unchanged.

The review separates EXTERNALLY_ANCHORED/MECHANICALLY_CHECKABLE items, EXPERT_REVIEWED/NON-GROUND-TRUTH items, AMBIGUOUS/MULTI-VALID items, and UNKNOWN/INSUFFICIENT-EVIDENCE items. An anchor supports only the proposition its verification method entails; synthetic protocol competence cannot be generalized to natural-language adjudication. Expert-panel concordance is descriptive and must not be scored as truth-based accuracy. Reviewer IDs, organizations, and keys do not prove independence; provenance and dependency disclosures must retain unknown edges.

The initial design's reference-panel step is therefore insufficient for trusted answer-key construction. Future implementation is blocked until typed evidence/provenance records, scoped qualification claims, dependency graph, separate anchor-vs-panel metrics, and pre-registered precision/sample-size rules are specified. No arbitrary sample threshold is accepted. SEGMENTATION-11 remains DESIGN ONLY: no implementation, CI PASS, real human feedback, SEGMENTATION-06 calibration update, or Final Held-out access. This is a design correction, not a result claiming that the trust-root problem has been solved.


### 2026-12-06 — SEGMENTATION-11 reference and qualification data contract

Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-REFERENCE-DATA-CONTRACT-01.md` as a logical schema proposal. It defines ReferenceItem, AnchorRecord, ReviewerJudgment, DependencyNode/Edge, ReferenceDecision, QualificationProtocol, and QualificationResult, with explicit evidence classes and proposition-level anchor scope. It keeps anchored task performance separate from expert-panel concordance, ambiguity preservation, and UNKNOWN abstention. Panel concordance is descriptive only; it cannot independently qualify correctness.

The contract requires immutable digests, dependency disclosure with UNKNOWN retained, append-only promotion references to SEGMENTATION-10 events/manifests, and disjoint qualification/target/source-family partitions. It specifies 15 semantic validation cases. It deliberately freezes no arbitrary sample size or accuracy threshold: estimands, clustering, interval method, precision/power objective, and stopping rule must be pre-registered before unblinding.

This is a design artifact, not runtime schema or implementation. Canonical serialization, span coordinate convention, evaluator access control, dependency disclosure procedure, sampling frame, and interval method remain open decisions. No human data, CI PASS, source calibration update, or Final Held-out access is claimed. SEGMENTATION-10 remains unchanged.


### 2026-12-06 — SEGMENTATION-11 serialization and span convention audit

Inspected `nca/segmentation10_adjudication_ledger.py`, `nca/cognition.py`, `nca/candidate_discovery.py`, and `nca/article_learning.py`; preserved findings in `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-EXISTING-CONVENTIONS-AUDIT-01.md`.

The existing SEGMENTATION-10 digest helper uses compact sorted Python JSON (`ensure_ascii=False`, `sort_keys=True`, compact separators), UTF-8 bytes, and SHA-256. Raw text hashes exact UTF-8 bytes without Unicode normalization. This behavior is now explicitly a compatibility boundary: historical SEGMENTATION-10 manifests/events must not be rewritten. The helper is not a declared cross-language canonicalization standard, so new distributed SEGMENTATION-11 records still need a versioned profile and golden byte vectors across runtimes; non-finite numbers and duplicate-key ingestion also need explicit rejection.

The existing text-span convention is confirmed as zero-based, half-open Unicode code-point offsets over the exact decoded Python string. This is documented in candidate discovery and validated with Python slicing in cognition/article learning. Recommend carrying the coordinate-system identifier and exact source digest on span records, validating source slices, preserving raw bytes when needed, and implementing explicit UTF-16/byte conversion adapters. No normalization or offset reinterpretation is permitted.

This was source inspection and documentation only. No code, old ledger, or CI workflow changed. No CI PASS, human adjudication, calibration update, or Final Held-out access is claimed.


## 2026-12-06 — SEGMENTATION-11 canonicalization and qualification statistics decision record

### Question
How can new SEGMENTATION-11 records be hashed consistently across low-cost distributed nodes and languages, and how can adjudicator qualification avoid false precision from correlated items or circular expert consensus?

### Repository and protocol review
- Rechecked the SEGMENTATION-11 data contract, existing serialization/span audit, reference root-of-trust review, CURRENT_STATE, and DEVELOPMENT_LOG on the active adjudicator-qualification branch.
- Confirmed SEG-10 uses Python compact sorted JSON with direct Unicode output and SHA-256; this is an observed legacy behavior, not a declared cross-language canonical standard.
- Confirmed existing text spans use zero-based, half-open Python Unicode code-point offsets over the exact decoded source string.
- Compared RFC 8785 JCS with RFC 8949 deterministic CBOR using the published RFC specifications. JCS offers a JSON-oriented deterministic representation; CBOR remains viable but adds a binary encoding/tooling surface.

### Decision record
- Added `SEGMENTATION-11-CANONICALIZATION-AND-QUALIFICATION-STATISTICS-DECISION-01.md`.
- Named the existing SEG-10 behavior `NCA-JSON-PYTHON-LEGACY-01` and froze it for historical compatibility only. No ledger event or manifest is changed.
- Proposed `NCA-JCS-SEG11-01` as the preferred new profile candidate, gated on independent Python/Node golden vectors and strict negative tests. It is not yet frozen or implemented.
- Kept source-text digest and JSON record canonicalization as separate concepts; no Unicode normalization or line-ending rewrite is permitted.
- Kept the span coordinate convention separate from JCS's UTF-16 property-key ordering; UTF-16 consumers must convert explicitly.
- Defined separate qualification estimands for schema compliance, anchored task performance, expert-panel concordance, ambiguity preservation, and UNKNOWN abstention.
- Specified source/context-family clustering, interval-method selection, precision/power planning, and non-confirmatory pilot handling. No arbitrary sample count or score threshold was selected.
- Defined role separation and phase barriers for sampling, anchor/reference building, blind collection, submission closure, evaluation, target custody, and Final Held-out custody. Process separation is not represented as a security guarantee.

### Limits and status
- Design proposal only. No runtime implementation, multi-runtime conformance run, human adjudication data, sample-size calculation, CI run, or calibration update.
- Final Held-out remains sealed.
- SEG-10 historical hashes/events remain unchanged.
- The RFC references support the standards comparison; they do not establish that a particular library or implementation is conformant.

### Next
Perform a branch/HEAD integrity check, then design the golden-vector corpus and exact digest envelope. Only after the protocol decisions are reviewed should the repository add isolated canonicalization code and tests. Do not touch production cognition or SEG-10 ledger code in that step.


## 2026-12-06 — SEGMENTATION-11 golden-vector corpus seed

### Work performed
- Added provisional fixture `experiments/NCA-3.0-LEXICON-02/fixtures/segmentation11/NCA-JCS-SEG11-GOLDEN-VECTORS-01.json`.
- Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-GOLDEN-VECTOR-CORPUS-DESIGN-01.md`.
- Positive vectors cover empty object, boolean/null, Chinese and Unicode values, combining sequence, astral-plane character, escaping, array order, safe integers, and the UTF-16 property-key ordering edge where U+1F600 sorts before U+E000.
- Raw-source vectors distinguish NFC/NFD and LF/CRLF exact UTF-8 byte sequences.
- Negative vectors cover duplicate keys, non-finite numbers, lone surrogates, and unsafe integer input.

### Preserved preparation error
The first fixture commit contained several expected SHA-256 values that did not correspond to the final canonical strings/property order. This was caught during a local byte/hash recomputation. A follow-up commit corrected the current fixture. The initial incorrect commit remains in history; it is not erased. This is a fixture-preparation failure, not a model-learning result or runtime conformance result.

### Status and limitations
- Current fixture expected digests were recomputed from the exact stored canonical JSON strings, but have not yet been checked against an independent RFC 8785 implementation.
- No Python/Node runtime comparison, canonicalizer implementation, automated tests, or CI run has occurred.
- The corpus is a seed set, not a complete RFC 8785 conformance suite; number formatting edge cases and additional parser rejection cases remain.
- No SEG-10 code, cognition/learning code, source posterior, human qualification data, or Final Held-out data was changed or accessed.

### Next
Verify the canonical strings and hashes against a pinned independent RFC 8785 implementation; then run a second independent runtime against the same repository-owned vectors. Preserve any mismatches as failed evidence and version any changed fixture. Only after the conformance gate passes should a digest envelope and isolated production helper be considered.


### 2026-12-06 — SEGMENTATION-11 independent JCS runtime harness

Added an isolated executable harness rather than implementing a local canonicalizer. Python is pinned to Trail of Bits `rfc8785==0.1.4`; Node.js is pinned to RFC-8785-Appendix-G-listed `canonicalize@5.1.0`. The workflow targets Python 3.11 and Node.js 22 and runs the implementations in separate jobs.

The Python harness checks seven positive canonical byte strings and SHA-256 values, four exact raw-source UTF-8 digests, and seven strict-ingestion negative cases. It rejects duplicate object keys before dictionary construction, non-finite constants, invalid Unicode scalar strings, and unsafe integers under the proposed NCA ingestion policy. The Node harness independently checks the seven positive vectors and four raw-source digests.

A limitation is explicitly retained: native Node `JSON.parse` does not reject duplicate object keys, so the current Node harness does not claim negative-input parser coverage. Unsafe-integer rejection is an NCA ingestion constraint layered above JCS, not a behavior attributed to the canonicalizer package. Broader ECMAScript number-formatting vectors, including exponent formatting and negative zero, remain outstanding.

Added `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-11-INDEPENDENT-JCS-RUNTIME-HARNESS-01.md` and `.github/workflows/segmentation11-jcs.yml`. At this log entry, no exact-head workflow result had been observed. No runtime PASS, cross-runtime conformance, or profile freeze is claimed. SEG-10, cognition/learning, calibration, human adjudication, and Final Held-out remain untouched.


### 2026-12-06 — SEGMENTATION-11 harness path correction and CI dispatch

Static review found the first Python test harness path resolved to repository-root `fixtures/` instead of `experiments/NCA-3.0-LEXICON-02/fixtures/`. The incorrect harness commit is preserved in history; the path was corrected in a follow-up commit before claiming any test result. The Node harness path was checked against the same fixture location.

Corrected harness HEAD `02d5aa991436fe7a97af143b808afe92de39d6e7` triggered Push workflow run [47611498604](https://github.com/xinghunbuxiu/nca/actions/runs/47611498604). At the time of this entry, both Python and Node jobs were queued. No runtime result is claimed. The profile remains provisional.


### 2026-12-06 — pinned upstream corpus and RFC 8785 Appendix B

Added the six input/output fixtures from `cyberphone/json-canonicalization` at pinned commit `32a48195b9b20fe67b1795e39e4509f14d860b45` (arrays, french, structures, unicode, values, weird). Each fixture records source paths and upstream Git blob IDs. Added 26 RFC 8785 Appendix B samples represented as exact IEEE-754 binary64 hex bit patterns. Both Python and Node reconstruct the binary64 value from the bytes before serialization; this avoids conflating decimal parsing with the serializer under test.

Run `47613042532` passed in both runtimes for the upstream corpus and Appendix B vectors. This is bounded evidence, not a full conformance claim. The RFC safe-integer recommendation is not imposed on the JCS serialization vectors; the stricter safe-integer rule belongs to NCA's proposed record-ingestion policy.

A separate Node strict-ingestion check was added using pinned `jsonc-parser@3.3.1` for duplicate-aware syntax inspection, plus checks for lone surrogate values and unsafe integer input. This parser is not a canonicalizer. Run `47613088841` was queued/in progress when recorded. No result is claimed until its two jobs complete.

The upstream project's 100-million-number corpus was documented but not downloaded or run. No profile freeze, production digest helper, SEG-10 rewrite, cognition/learning change, calibration update, or Final Held-out access occurred.


### 2026-12-06 — strict Node ingestion CI result

Run `47613088841` completed successfully in both jobs. The Node harness's strict ingestion layer, using pinned `jsonc-parser@3.3.1`, rejected all seven current negative fixtures, including duplicate object keys and lone surrogate inputs. The parser is not used for canonicalization. This establishes only the current fixture-level behavior; it is not a general parser security proof or complete I-JSON conformance claim.


### 2026-12-06 — exact-head two-runtime CI confirmation

Workflow run `47613144335` completed at the documentation-synchronized branch head with both Python and Node jobs SUCCESS. The Node strict parser integration using `jsonc-parser@3.3.1` passed all seven negative fixtures. The JCS serializer remains `canonicalize@5.1.0`; the parser is only an input-validation layer.

Current checked scope: seven hand-authored positive vectors, six pinned upstream input/output cases, 26 RFC 8785 Appendix B binary64 samples, four raw-source UTF-8 digest cases, and seven negative inputs. This is a bounded corpus, not full RFC conformance. No 100-million-value upstream number corpus, production helper, digest envelope, or profile freeze is claimed.


### 2026-12-06 — deterministic binary64 cross-runtime differential added

Added a reproducible xorshift64* sample generator (fixed seed `0x4E43415345473131`) producing 10,000 finite IEEE-754 binary64 bit patterns. The Python reference reconstructs each exact bit pattern and serializes it with `rfc8785==0.1.4`; a Node runner reconstructs the same words and serializes with `canonicalize@5.1.0`. The test compares ordered canonical number tokens byte-for-byte and prints input/output SHA-256 summaries.

The Python CI job now provisions Node.js 22 and the pinned Node implementation, allowing a true same-input differential comparison rather than merely observing two separate green jobs. The independent Node job remains unchanged. The implementation and protocol are recorded in `SEGMENTATION-11-DETERMINISTIC-BINARY64-DIFFERENTIAL-01.md`.

The workflow result is pending and must be checked against the latest branch head before any pass claim. This is a bounded 10,000-value sample, not a full RFC conformance claim. The upstream 100-million-value corpus remains unrun. No profile freeze, production helper, SEG-10 rewrite, or cognition/learning change is made.


### 2026-12-06 — binary64 differential failure retained and corrected

The first differential attempt at `c686a74eca8d0490d8f82512a425a2e1fd072444` failed because the Python test sent literal backslash-n text rather than newline-delimited binary64 words to the Node runner. The failure is intentionally retained in Git history. The test input framing was corrected in `1bc2e3ca08556ed81b0bb84124e2166f21143577`.

Corrected workflow run `47613507705` completed successfully in both jobs. The Python job ran all six test methods. The 10,000 finite binary64 values matched exactly between Python `rfc8785==0.1.4` and Node `canonicalize@5.1.0`. Fixed seed: `0x4E43415345473131`. Input-word SHA-256: `c25cac556603bc9604edf561481f2580275297913344eca846690feb119cc90a`. Canonical-token SHA-256: `55623bdd8238180d19bf71cc99a79107f5817f06293e3675f01f1e09633fd6e3`.

This closes only the deterministic 10,000-value differential test. It is not full RFC conformance and does not authorize profile freeze. The upstream 100-million-value corpus remains unrun.


### 2026-12-06 — binary64 differential failure retained and corrected

The first differential attempt at `c686a74eca8d0490d8f82512a425a2e1fd072444` failed because the Python test sent literal backslash-n text rather than newline-delimited binary64 words to the Node runner. The failure is intentionally retained in Git history. The test input framing was corrected in `1bc2e3ca08556ed81b0bb84124e2166f21143577`.

Corrected workflow run `47613507705` completed successfully in both jobs. The Python job ran all six test methods. The 10,000 finite binary64 values matched exactly between Python `rfc8785==0.1.4` and Node `canonicalize@5.1.0`. Fixed seed: `0x4E43415345473131`. Input-word SHA-256: `c25cac556603bc9604edf561481f2580275297913344eca846690feb119cc90a`. Canonical-token SHA-256: `55623bdd8238180d19bf71cc99a79107f5817f06293e3675f01f1e09633fd6e3`.

This closes only the deterministic 10,000-value differential test. It is not full RFC conformance and does not authorize profile freeze. The upstream 100-million-value corpus remains unrun.


### 2026-12-06 — official ES6 number corpus: 100,000-line prefix reproduced

Added a local reproduction of the upstream cyberphone JSON Canonicalization Scheme number-sequence generator and a CI gate for 100,000 lines. The implementation follows the documented sequence: 200 static IEEE-754 values, 2,000 consecutive positive subnormal values, then SHA-256 chained 32-byte blocks interpreted as little-endian uint64 values, excluding zero and non-finite values.

CI run `47614750150` on head `ccf53ac2454a7f2370dd4d06236ac747ed7bda25` completed with both Python and Node jobs SUCCESS. Node 22.23.5 reproduced all three published checkpoints:
- 1,000 lines: 37,967 bytes; SHA-256 `be18b62b6f69cdab33a7e0dae0d9cfa869fda80ddc712221570f9f40a5878687`.
- 10,000 lines: 399,022 bytes; SHA-256 `b9f7a8e75ef22a835685a52ccba7f7d6bdc99e34b010992cbc5864cd12be6892`.
- 100,000 lines: 4,031,728 bytes; SHA-256 `22776e6d4b49fa294a0d0f349268e5c28808fe7e0cb2bcbe28f63894e494d4c7`.

This is a prefix generator reproduction and checksum match, not a 1m/100m run or a full JCS conformance proof. The 100m corpus remains unrun; profile remains PROVISIONAL.


### 2026-12-06 — corpus generator bounded-memory update and 1m gate queued

The official ES6 number corpus generator now flushes output in bounded 4,096-line buffers. This avoids holding the full generated corpus in memory and prepares for larger reproducible runs. CI was expanded to 1,000,000 lines, with the published 1m checkpoint (40,357,417 bytes; SHA-256 `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16`) included in the generator's runtime checks.

The 100,000-line prefix already passed all published checkpoints at 1k, 10k, and 100k in run `47614750150`. The 1m run `47614822613` was queued when this entry was written; its result remains pending. No 10m/100m run or JCS profile freeze is claimed.


### 2026-12-06 — official ES6 number corpus: 1,000,000-line prefix reproduced

Workflow run [47614867347](https://github.com/xinghunbuxiu/nca/actions/runs/47614867347), exact head `3d1e7841657c6f2d0ee645a481ccd3ad7c3a772e`, completed successfully. Both `node-reference` and `python-reference` jobs reported SUCCESS. The Node step “Reproduce official ES6 number corpus through 1,000,000 values” also succeeded. Its in-process assertions verified the published checkpoints at 1k, 10k, 100k, and 1m. The 1m checkpoint is 40,357,417 bytes with SHA-256 `49415fee2c56c77864931bd3624faad425c3c577d6d74e89a83bc725506dad16`.

This supersedes only the earlier pending status; that pending note remains preserved. The 10m and 100m checkpoints remain unrun, and the 4.04 GB full corpus was not generated. This is not full RFC 8785 conformance and does not authorize JCS profile freeze. No SEG-10, cognition/learning, calibration, adjudication, or Final Held-out changes/access occurred.


### 2026-12-06 — SEG-11 anchored task taxonomy and pilot design

Added `SEGMENTATION-11-ANCHORED-TASK-TAXONOMY-AND-PILOT-DESIGN-01.md` to define a bounded qualification pilot without circular panel-derived ground truth. It separates P0 protocol mechanics, P1 natural-text source alignment with exact source/offset anchors, P2 linguistic segmentation judgment as expert-reviewed non-gold, and P3 ambiguity/UNKNOWN handling.

The central scope restriction is explicit: exact source digests and deterministic substring/code-point-offset checks establish source identity and offset correctness, not semantic segmentation correctness. P0/P1 anchored results and P2/P3 descriptive results must be reported separately; expert-panel concordance cannot be pooled into anchored accuracy. The pilot is exploratory only until source sampling, family clustering, access controls, and a precision/power plan are frozen. No thresholds or sample sizes were invented. No human data, qualification status, SEG-10 event, SEG-06 calibration, production cognition/learning code, or Final Held-out data was changed/accessed.


### 2026-12-06 — SEG-11 P1 sampling and corpus governance proposal

Added `SEGMENTATION-11-P1-SAMPLING-AND-CORPUS-GOVERNANCE-PROPOSAL-01.md` as a provisional protocol proposal. It defines the source artifact/source family/item hierarchy, conservative family clustering, rights and provenance eligibility, strict UTF-8 decoding, exact-byte and decoded-text digests, no Unicode/newline normalization, deterministic unique/repeated/absent excerpt construction, controlled context windows, blind custody, and required reporting strata. It recommends (but does not freeze) a Simplified Chinese + English exploratory scope with language-specific reporting and separate informational/public-domain literary strata. No corpus was acquired, no license was verified, no human/candidate data was collected, and no qualification result was produced. Open decisions remain explicit for approval in a later version. All earlier experiment records remain intact.


### 2026-12-06 — SEG-11 P1 synthetic source-alignment harness

Added deterministic synthetic fixture generation and independent Python/Node verification. Fixture cases cover Simplified Chinese, English, unique/repeated/absent matches, overlapping occurrences, combining marks, astral-plane characters, and CRLF. Python mutation tests deliberately corrupt offsets, occurrence class, source text, and digests to ensure rejection. The Node verifier independently converts JavaScript UTF-16 positions to Unicode code-point offsets and checks exact matches and slices. CI wiring was added; validation remains pending until the exact-head workflow completes. These are synthetic protocol-mechanics checks only. No external corpus, human/candidate data, or qualification result exists. No prior experiment was rewritten.


### 2026-12-06 — SEG-11 P1 candidate submission contract and independent evaluator

Defined the P1 candidate response envelope and an independent evaluator. Candidate output contains only task ID, exact-source digest, coordinate system, occurrence class, code-point offsets, and exact spans. The evaluator verifies the frozen manifest's UTF-8 source digests and recomputes all exact occurrences itself; candidate-provided answers are never treated as reference truth. Overlapping matches are included, offsets are zero-based/half-open Unicode code points, and normalization is forbidden.

Added distinct per-task outcomes for exact match, missing response, duplicate response, unknown task, malformed response, digest mismatch, coordinate mismatch, wrong occurrence class, wrong offsets, and wrong spans. The CLI creates report files exclusively and refuses to overwrite an existing path. Adversarial tests cover astral offset shifts, Unicode normalization substitution, omitted/fabricated occurrences, incorrect class, digest substitution, duplicate/missing/unknown responses, boolean offsets, extra keys, and duplicate manifest task IDs.

Exact-head workflow run 47631467402 at SHA 18320922d97550657ba2feb2eb160d2a0e821827 completed with both Python and Node jobs SUCCESS; the evaluator adversarial test step passed. Scope is limited to the nine synthetic fixtures. No real corpus or human candidate was used, no qualification or threshold was assigned, and SEG-10, SEG-06, production cognition/learning, and Final Held-out remain untouched. The earlier synthetic-harness pending note is retained as history; this entry records the later successful validation. No earlier experiment or failure record was overwritten.


### 2026-12-06 — SEG-11 P1 candidate package and sealed answer-key isolation

Implemented a deterministic package builder that splits the nine synthetic P1 tasks into (1) a candidate-visible task package and (2) a separate evaluator-only answer key. The candidate package exposes only task identity, exact source and excerpt text, their digests, coordinate system, and full-source context policy. It does not expose occurrence classes or expected offsets. The sealed key records those expected answers and binds to the candidate package digest.

Added a package-aware evaluator that checks package digest, answer-key binding, task identity/order, exact UTF-8 source/excerpt digests, and recomputes occurrence classes and overlapping code-point offsets before scoring. Candidate submissions use schema v02 and must reference the exact package digest. Added adversarial tests for answer-field leakage, package mutation, answer-key mismatch/tampering, cross-package submissions, and duplicate task IDs.

Exact-head workflow run 47638575774 at SHA 27f8c4c9fa0563ab227847ab754a94b1cce98f3e completed with Python and Node jobs SUCCESS; package-isolation tests passed. The local canonical-JSON SHA-256 package digest is explicitly not the provisional JCS profile, not a signature, and not a trust anchor. Separating output files does not by itself enforce access control: the answer key must be stored and accessed separately by an authorized evaluator, with independent custody and immutable submission intake. Scope remains nine synthetic fixtures only; no real corpus, human candidate, qualification, threshold, or Final Held-out access. No earlier experiment record was overwritten.


### 2026-12-06 — SEG-11 P1 append-only blinded submission intake

Added an intake component that receives only the candidate-visible package and a schema-v02 submission. It validates strict UTF-8 JSON, safe submission IDs, the exact package digest, and envelope shape; it does not evaluate responses or require access to the sealed answer key. Each submission is stored under an exclusively created per-submission directory, preserving exact raw bytes, with a receipt containing raw-byte SHA-256, byte length, package digest, host-reported timestamp, and NOT_EVALUATED status. Duplicate IDs, traversal IDs, mismatched package references, extra fields, and invalid UTF-8 are rejected. Partial I/O artifacts are preserved rather than automatically deleted.

Exact-head workflow run 47638761389 at SHA 19155c99d21cf7abd994d327699a3fa3b29b4833 completed with Python and Node jobs SUCCESS; all six intake tests passed. Important limitation: the host timestamp is not independently attested, local directory permissions are not a hardened access-control system, and this is not WORM storage or a remote trusted custodian. The answer key still requires separate evaluator-controlled storage and operational access restrictions. The pilot remains synthetic-only; no human candidates, qualification, threshold, or Final Held-out access. No earlier experiment record was overwritten.


### 2026-12-06 — SEG-11 P1 run freeze and evaluator-unseal lifecycle

Implemented a local run lifecycle prototype. A run-opening event binds run ID and candidate-package digest. Freeze verifies every submission against its intake receipt and creates a manifest binding submission IDs, raw-byte digests, exact receipt-file digests, byte lengths, and event sequence. The append-only event ledger hash-chains RUN_OPENED, RUN_FROZEN, and EVALUATOR_UNSEALED. Unseal requires the exact frozen-manifest digest and rechecks the frozen submission and receipt bytes before appending the evaluator-unseal event. Intake can be bound to a run directory and rejects submissions after freeze.

Added nine adversarial tests and wired them into the Python CI job. The test cases cover intake after freeze, duplicate freeze, unseal before freeze, altered submission or receipt after freeze, wrong package binding, duplicate submission ID, and event-chain tampering.

Important limits: this is a single-writer local-filesystem prototype. It does not close cross-process races between intake and freeze, enforce OS/account separation, provide authenticated evaluator identity, trusted timestamps, WORM storage, signatures, remote custody, or an independent audit service. A hash chain is not authenticity or secrecy. Each run must use a dedicated intake directory, and the answer key remains in out-of-band evaluator-controlled storage. CI validation pending at this log entry; no real corpus, human candidates, qualification, thresholds, or Final Held-out access. Earlier failures and records remain untouched.

Exact-head Push CI #47639315596 at SHA `5eb4ced0cb3b756bf1e3ce2848f3dfbe67dfcf27` completed SUCCESS; both Python and Node jobs passed, including the new P1 run lifecycle test step and existing intake test step. This validates the tested local prototype, not secure custody or a real candidate pilot. No earlier records were overwritten.

#### Preserved failure — P1 lifecycle edge-case hardening CI #47645290973

The first CI run after adding partial-intake, directory-binding, manifest-byte, and lifecycle-transition checks failed in the new unknown-transition test. The fixture emitted a literal backslash followed by `n` rather than a line-feed delimiter, causing JSONL parsing to fail with `JSONDecodeError: Extra data` before reaching the intended state-machine assertion. The other 12 lifecycle tests passed. This was a test-fixture defect, not evidence that the transition validator accepted an unknown event. Corrected the byte literal in commit `78f2db4a65b147903a9d93dd0f48b009a9d62dc8`; rerun pending. The failed run and original test commit remain unchanged.


### 2026-12-06 — SEG-11 P1 lifecycle edge-case hardening and role-separation runbook

The lifecycle audit found two gaps after the prior green run: incomplete intake directories could be silently omitted by the freeze scan, and the supported intake CLI allowed omission of `--run-dir`. Hardened freeze to reject partial, symlink, non-directory, and directory/receipt-ID mismatch entries; verify every submission against its receipt; and hardened unseal to verify exact frozen-manifest file bytes, canonical digest, run/package binding, and submission count. The lifecycle state machine now rejects unknown event types and invalid orderings. The supported CLI requires `--run-dir`; the Python API retains an optional argument only for legacy isolated unit tests, so this does not constitute an authorization boundary.

Added four adversarial tests. First CI attempt #47645290973 failed because the unknown-transition test fixture emitted a literal `\\n` rather than a newline, causing JSONL parse failure before the assertion. This failure is retained. Corrected the fixture in `78f2db4a65b147903a9d93dd0f48b009a9d62dc8`; exact-head CI #47645337769 passed both Python and Node jobs. Subsequent documentation commits are undergoing their own exact-head CI validation.

Added the P1 operational role-separation and custody runbook. It requires distinct candidate, intake custodian, answer-key custodian, and evaluator identities, with an independent witness recommended; it defines storage boundaries, freeze/unseal access timing, incident handling, and pilot gates. This remains a paper runbook, not implemented access control. No real-text/human pilot is authorized until role separation, access testing, independent evidence retention, rights review, and preregistered precision/power and stopping rules are satisfied. No earlier experiment records were overwritten.

Exact-head validation for this hardening batch completed at SHA `78900a6f1c9baf42a3fded6b087633bf466d7234`: CI #47645489535 SUCCESS, Python and Node jobs SUCCESS, including all 13 lifecycle tests. Compare to research baseline: ahead 124 / behind 0. The runbook is documentation of required external controls; no account-level role separation has been implemented. This entry records the exact validated commit and does not overwrite the earlier failed run.


### 2026-12-06 — SEG-11 P1 orphan-freeze and unseal path hardening (CI pending)

A code audit identified a crash-recovery edge: if the frozen manifest was created but appending the `RUN_FROZEN` event failed, a retry could collide with the existing manifest and leave the run unusable. The freeze operation now detects that orphan artifact and refuses retry with an explicit instruction to preserve the run and start a new run. No automatic deletion, rewrite, or recovery claim is made.

The unseal path now validates the submission list and every submission ID before constructing paths; rejects symlinked or non-directory intake roots/directories; and rejects symlinked or non-regular submission/receipt files. Three adversarial tests cover orphan-manifest preservation, symlink rejection, and path-traversal ID rejection.

Implementation commits: `f294da7b6bac76920caee03f12d785d7b25dbe8c` (lifecycle code), `5e7da9182c995ee7826ae2760fee38d4c092ae31` (tests). Exact-head Actions run was not yet listed when this entry was written; validation remains pending. This change does not address the known concurrent intake/freeze race, and the prototype remains single-writer/local-filesystem only. Prior failures and experiment artifacts are retained.


### 2026-12-06 — Retained test-fixture failure and correction for unseal path test

CI #47647469718 failed in the newly added unsafe-manifest-submission-ID test. The fixture wrote literal backslash+n bytes instead of actual newline bytes into the reconstructed JSONL event ledger, so JSON parsing failed before the intended unsafe-path assertion. The other 15 lifecycle tests passed; the Node reference job passed. This is recorded as a test-fixture failure, not as evidence of a validator defect or a passing test. Corrected the newline byte literals in commit `18548bd4d8e66bcf4dcf261ae919de59db98f000`. Exact-head CI #47647583984 was queued when this entry was written. The failed run and correction remain visible in history.


### 2026-12-06 — SEG-11 P1 Intake/Freeze mutual exclusion (validation pending)

Implemented a shared run lifecycle lock using atomic exclusive file creation on the run directory. Run-bound Intake holds it across the open-state check, submission file write, and receipt write. Freeze holds the same lock across intake enumeration, frozen-manifest creation, and RUN_FROZEN event append. Therefore two cooperating processes using the supported interfaces cannot overlap those critical sections: either Intake completes before Freeze scans, or Freeze completes first and the later Intake sees a closed run. A lock already present causes a fail-closed error.

A crash may leave a stale lock. The implementation intentionally does not auto-delete it or infer whether the interrupted operation was safe to resume; preserve the run and use a new run after review. This is not distributed locking, not a guarantee for arbitrary network filesystems, and not an OS-enforced access-control boundary. The legacy Python API path with no run_dir remains for isolated historical tests only; the CLI requires --run-dir.

Added tests for both Intake and Freeze rejecting a held lock, plus cleanup after an exception. Commits: a2b8c17, 4f5e7b9, 5ddb7a5, 99ae060. Exact-head CI validation pending. Earlier failed tests and correction records remain intact.


## SEG-11 P1 audit export implementation and first-failure record

- Implemented an offline ZIP audit export and verifier for a frozen run. The package contains exact manifest/event/submission/receipt bytes and a SHA-256/length inventory; answer keys and identity mapping are explicitly excluded.
- Four adversarial tests cover round-trip verification, payload mutation, duplicate ZIP entries, and path traversal.
- CI #47648977037 failed in the tamper test because the verifier treated a ZIP entry with no Unix file-type bits as unsafe. This was a verifier compatibility defect, not evidence of archive tampering. The fix in `a702aa912d1067839bedbdc2f053fa6ffe7ab54f` accepts unspecified type bits or regular files while continuing to reject symlinks and special types.
- Exact-head CI #47649032462 passed: Python and Node jobs SUCCESS; all four audit-export tests passed.
- The inventory is unsigned and does not create authenticity. A witness must preserve the archive SHA-256 and event-chain head outside the Intake host. Same-host export cannot independently attest source truthfulness.


### 2026-12-06 — signed independent witness receipt prototype

Added a witness-side workflow that verifies a frozen audit archive and signs a canonical receipt with a witness-controlled RSA key via OpenSSL. The receipt binds the archive digest/length, run ID, manifest digest, event-chain head, witness key fingerprint, witness label, host-reported time, and custody reference. The verifier checks the detached signature, public-key fingerprint, and all archive bindings. Four tests cover round-trip, receipt tampering, archive substitution, and wrong public key.

The first CI run #47649911011 passed Python and Node. Its witness test module ran 11 tests because the initial test class inherited the audit-export test class; four inherited tests were redundantly rerun. The test module was refactored to isolate four witness-specific tests in commit `c9a43829bf2b7783149babec6813fae8d64d7c2f`; exact-head CI is pending. The protocol document includes key setup and use.

A signature authenticates the key operation, not the claimed human/organization identity; public-key fingerprint and identity binding must be authenticated independently. Timestamp remains host-reported, and custody reference is not proof of WORM. No HSM, revocation, trusted timestamp, or remote witness infrastructure is implemented. No real pilot or Final Held-out access.


### 2026-12-06 — signed witness receipt hardening: preserved failure and exact-head pass

The initial signed witness receipt implementation passed CI #47649911011. Its test class initially inherited the audit-export test suite, so the module ran redundant inherited cases; the suite was refactored to standalone witness tests and passed in #47650013705. Output-path hardening (exclusive create, no output overwrite/symlink following, distinct receipt/signature paths, regular key-file checks) passed in #47650128639.

A new signature mutation test exposed a genuine issue in CI #47650191247: OpenSSL's RSA digest verification accepted a valid signature with an extra trailing byte. Added an exact RSA signature-length check derived from the public modulus before invoking OpenSSL. The first CI after this code change, #47650323885, failed only because the test expected the OpenSSL verification error while the stricter implementation correctly rejected the malformed length earlier. Updated the assertion to accept the intended length rejection.

Exact-head CI #47650377083 at `4b7b9919d07476860080806056b78993c889b72d` passed both Python and Node jobs. The witness-specific module passed 7/7 tests: archive substitution, receipt mutation, same output path, signature mutation, signed round trip, symlink output protection, and wrong public key. All earlier failed runs remain recorded; they are not overwritten.

The signature proves possession/use of a key, not real-world witness identity. The public-key fingerprint must be authenticated out of band. Timestamp remains witness-host-reported, custody reference is not proof of WORM, and no HSM, key revocation, trusted timestamp authority, or remote witness identity service exists. No real pilot or Final Held-out access.


#### Preserved failure — independent witness verifier CI #47650769398

The first run after separating the witness verifier from the exporter failed because the new independent parser referenced the submission-ID regular expression without defining it in the witness module. Eight tests errored at that missing symbol; this was an implementation wiring defect, not a failed archive-integrity assertion. Added the explicit safe-ID expression in commit `9db02cbc0ee5343c6bc732cbaca7c233361f3fe4`. Exact-head validation for that correction is pending. The failure remains preserved.

### 2026-12-06 — independent witness-side audit archive verifier

Separated the witness verification path from the Intake/exporter implementation. The witness module now independently parses the ZIP and checks entry path/type safety, duplicate names, inventory membership and SHA-256/length, frozen manifest digest, event-chain hashes and lifecycle sequence, run/package/freeze bindings, each raw submission envelope and intake receipt, and the exact allowed path set. Both witness receipt creation and receipt verification use this independent parser.

Added cross-check coverage against the exporter verifier and a case where an unexpected semantic path is added together with a self-consistent inventory entry. The first CI #47650769398 failed because the new module referenced the safe submission-ID regex without defining it; the fix was committed in 9db02cbc0ee5343c6bc732cbaca7c233361f3fe4. Exact-head CI #47650807940 passed Python and Node; all nine witness-specific tests passed. Failure and correction remain preserved.

This is implementation independence only, not organizational independence or independent authorship: both validators remain in the same repository and share the same protocol design. A real witness should independently review or maintain its verifier and retain the verifier version/digest with the receipt. No real pilot or Final Held-out access.
### 2026-12-06 — witness verifier source-version digest binding

Added a witness verifier ID and exact source-file SHA-256 to each signed receipt. Verification validates the recorded digest format and reports both the receipt's historical digest and the current verifier digest, rather than rejecting older receipts after the verifier source evolves. This makes the verification implementation used at signing time traceable while preserving later verification capability.

Exact-head CI #47651114751 at 9e4aa5f3fe27b0a47e1837b89db17b83c4aefce6: Python job SUCCESS; Node job queued at this entry. The exact-head result must not be called fully green until Node completes.
### 2026-12-06 — witness verifier historical-version compatibility

Receipt verification now validates and reports the verifier source digest recorded at signing time without requiring it to equal the currently running source. This permits a later verifier version to validate an older signed receipt while exposing both the historical and current source digests and a match flag. Added a regression test that simulates a later verifier digest.

Exact-head CI #47651282247 at 9ac06e812ebc58bf2bf67d5a2465eff5586298fe passed Python and Node. The witness receipt/verifier suite passed 10/10, including historical-version compatibility and independent archive checks. Earlier failures (OpenSSL trailing-byte acceptance, assertion timing, and missing safe-ID regex) remain preserved in prior entries.

### 2026-12-06 — SEG-11 P1 mandatory witness receipt gate (implementation; CI pending)

Added a strict witness-gated evaluator-unseal path. After freeze, the audit archive and signed witness receipt must be supplied. The gate runs under the run lifecycle lock, independently verifies the archive, verifies the detached RSA signature and trusted public-key fingerprint, and checks the receipt's run ID, frozen-manifest digest, and event-chain head against the local frozen run. It appends WITNESS_RECEIPT_VERIFIED with exact SHA-256 bindings for the archive, receipt, detached signature, public key, verifier ID/source digest, manifest, and frozen event-chain head. Strict unseal accepts only OPENED→FROZEN→WITNESS_RECEIPT_VERIFIED and then appends EVALUATOR_UNSEALED.

The supported lifecycle CLI now requires the archive, witness receipt, detached signature, and trusted public key. The previous unwitnessed behavior remains only as explicitly named unseal_for_evaluator_legacy() for historical synthetic tests; the CLI has no legacy bypass. Added four gate tests and a CI test step. Validation is pending at this entry; do not describe the new gate as CI-passing until exact-head Python and Node jobs finish.

This is not hardened custody. The local hash-chained event ledger is not authenticated against a privileged filesystem writer; witness public-key fingerprint and identity binding remain out-of-band; timestamps and custody references remain untrusted assertions. No real pilot, real corpus, human candidate, qualification threshold, or Final Held-out access. Earlier experiment and failure records remain unchanged.


#### Preserved failure — first witness-gate CI #47652581862

The first exact-head run for the witness-gate implementation failed in the existing lifecycle compatibility suite at SHA `012bb57cb4e46fafab238ba2d2bf0b5aab6b06fb`. Seventeen of eighteen lifecycle tests passed. The remaining pre-freeze-unseal test expected the established `before freeze` diagnostic, but the newly named legacy wrapper rejected the state earlier with a generic legacy-path error. This was a compatibility/diagnostic regression; it did not demonstrate an unauthorized unseal. The wrapper was corrected in `c755c7334a822237c623e177bd4eebbccde47121` to delegate the one-event state to the existing frozen-state validator, preserving the precise pre-freeze rejection. The failed run remains unchanged; exact-head validation of the correction is pending.


Exact-head correction validation: code commit `c755c7334a822237c623e177bd4eebbccde47121` passed Push CI #47652634718. Python and Node jobs both completed SUCCESS. The lifecycle suite passed 18/18, audit export 4/4, independent witness receipt 10/10, and mandatory witness-gate 4/4. The new strict path rejects unseal without a witness event, accepts a valid signed receipt, rejects a malformed signature without appending an event, and rejects replay. This validates the tested local prototype only. The subsequent documentation status update is not itself claimed to have an exact-head CI run.


The documentation-updated exact HEAD `1e039ea7a3a5251f78ffc019f200d8076bc0889a` also passed Push CI #47652743034 with Python and Node jobs SUCCESS. The state/protocol/log documentation and witness-gate implementation were therefore validated together at that exact HEAD. This later documentation-only commit records the result; its own CI run is checked separately.


### 2026-12-06 — SEG-11 P1 witness-gate adversarial hardening (CI pending)

Adversarial review found that strict unseal previously trusted the local WITNESS_RECEIPT_VERIFIED event after recording it, without re-reading the witness artifacts. If archive, receipt, or signature bytes changed between recording and evaluator release, the strict unseal function did not itself detect that post-recording substitution.

Corrected strict unseal to require the archive, signed receipt, detached signature, and trusted public key again. Under the lifecycle lock it now re-runs the independent archive verifier and RSA receipt verifier, compares current archive/receipt/signature SHA-256 values against the recorded event, and rechecks run ID, manifest digest, trusted public-key fingerprint, and frozen event-chain head before evaluator release. Artifact paths must be regular non-symlink files. CLI passes the same witness artifacts to both the recording gate and strict unseal.

Added tests for archive mutation after recording, signature mutation after recording, receipt mutation after recording, and a valid signed receipt from another run. Existing tests retain no-witness rejection, valid witnessed unseal, malformed signature rejection, and replay rejection. Exact-head CI is pending.

Residual trust boundary: a privileged local writer able to rewrite the event ledger and recompute its hash chain can forge a local WITNESS_RECEIPT_VERIFIED event. This prototype does not provide authenticated WORM storage, hardened custody, independent host attestation, or authenticated operator identity. The signed receipt and public key must remain independently retained and authenticated outside the run host.


First adversarial-hardening exact-head CI: commit `89c39a9ede147f39528a52d3d6bba889f3a8057a`, workflow run #47653571137, Python SUCCESS and Node SUCCESS. Witness gate tests passed 8/8, witness receipt tests 10/10, audit export tests 4/4. A subsequent path review found that record_witness_receipt joined the supplied run ID to the root before applying the lifecycle safe-ID validator. Added early validation and a path-traversal test in `436c8d57fab28f08603849987871d8ff2bf110d4` and `e3c6aa32f3fb5e04624ad99f247734715c1b0a80`. The follow-up exact-head CI is pending; the earlier green run does not cover these later commits.


Follow-up adversarial checks: witness-gate now validates safe run IDs before path construction (rejecting traversal identifiers). Strict unseal now cross-checks event-recorded witness identity, verifier ID/source digest, custody reference, timestamp trust label, and public-key fingerprint against the verified signed receipt. Added a regression test that modifies the local event identity and recomputes its event hash; the signature-derived identity must still win and unseal must fail. The test writes actual newline-delimited event bytes. These additional commits are not covered by CI #47653571137; latest exact-head CI is pending.


### 2026-12-06 — SEG-11 P1 evaluator concurrency and crash-state regression tests (CI pending)

The preceding exact-head baseline 5f3ebd1f92c764cf4f91c7828f8493e10c8e5811 completed CI #47653873773 with Python and Node jobs SUCCESS. This validates the preceding path-safety and signed-witness-metadata hardening, not the tests added below.

Added commit d8efd43d699a3c71d48978c9814e14b4b7ab9370 with three new mandatory-witness-gate tests:
1. Two separate OS processes race to unseal the same run. The invariant is exactly one successful release and one EVALUATOR_UNSEALED event.
2. Simulated crash after the witness event and before unseal, leaving a stale lifecycle lock. A retry must fail closed, preserve the lock, and leave the event ledger unchanged.
3. Simulated lost-response retry after EVALUATOR_UNSEALED was appended. A second unseal must be rejected and must not append another release event.

The race test exercises process-level lock contention rather than only same-process re-entry. It uses the Linux CI runner fork multiprocessing context; portability to Windows/spawn-only environments is not claimed. The crash test is a deterministic state simulation, not a power-loss or kernel-crash test. The current design intentionally does not auto-remove stale locks: preserve the run and manually review it; if state cannot be independently established, open a new run.

No exact-head workflow run was returned by the Actions lookup at the time of this entry. These new tests are pending validation; the prior green CI must not be used as evidence for this commit. No real candidate/corpus, production custody, distributed lock, threshold, SEG-10/SEG-06 modification, or Final Held-out access.


Exact-head validation for evaluator concurrency/crash regression tests: test commit d8efd43d699a3c71d48978c9814e14b4b7ab9370 passed Push CI #47655877610. Both python-reference and node-reference jobs completed SUCCESS. The mandatory witness-gate test step, including the two-process single-release race, stale-lock crash-state fail-closed case, and retry-after-unseal single-use case, completed SUCCESS. This does not establish power-loss safety, distributed locking, authenticated event storage, or production-grade custody. The documentation follow-up is separate from the tested code head.


### 2026-12-06 — SEG-11 P1 lifecycle write durability ordering

A further crash-consistency review found that lifecycle event and frozen-manifest writes called flush() but did not request fsync. Added file fsync after writing each event and the frozen manifest, and directory fsync after run-directory creation, initial event-ledger creation, manifest creation, lock creation, and lock removal. Freeze ordering is now manifest write → flush/fsync manifest file → fsync run directory → append RUN_FROZEN → flush/fsync event file. Lock acquisition/release also persists the directory-entry transition on supported local POSIX filesystems.

Added a focused test that tracks fsync file-descriptor types and asserts both regular-file and directory fsync occur during initialization/freeze/lock lifecycle. Exact-head Push CI #47656305531 at test commit bfb4a68f848368885e456fde7a3f3cac138ea1b6 passed: Python and Node jobs SUCCESS; lifecycle test step SUCCESS. Code commits: 1ce1ab04a0502a06c5c5a6209df7000ab5944061 and dd9f56804045da9e3949ed7f96e099a7629dabea; test commit bfb4a68f848368885e456fde7a3f3cac138ea1b6.

fsync is a durability request, not proof that storage hardware honors cache flushes. No power-loss fault injection, network-filesystem guarantee, WORM, privileged-writer protection, or production custody is claimed. The prototype should be restricted to a supported local filesystem and manually reviewed after ambiguous crash states.


### 2026-12-06 — SEG-11 P1 fsync failure must preserve lifecycle lock

Fault-injection review found that a failed fsync could leave an event or manifest readable in the current process while durable commit remained unconfirmed. Releasing the lifecycle lock after such an error would allow another operation to proceed on ambiguous state. Added DurabilityError wrappers for file and directory fsync failures; lifecycle_lock now preserves the lock when a DurabilityError escapes its critical section. Directory-open failures are classified the same way.

Added two failure-injection tests. A frozen-manifest fsync failure leaves the manifest artifact, no RUN_FROZEN event, and a stale lock; retries are blocked. An event-ledger fsync failure can leave RUN_FROZEN readable even though fsync failed; the stale lock remains and blocks subsequent operations. This deliberately treats the state as ambiguous rather than inferring success from readable cache contents.

Exact-head Push CI #47656598513 at code/test commit 15eafd0f59f34e8d5622d7bbc523b0a7182d367b passed: Python and Node jobs SUCCESS; lifecycle suite step SUCCESS. This is injected fsync-error validation, not physical power-loss or hardware-cache testing. Preserve the run and lock for manual review; do not auto-repair or delete.


### 2026-12-06 — SEG-11 P1 intake data durability

Extended the lifecycle fsync policy to append-only intake. Raw submission bytes and the generated receipt are now flushed and fsynced individually before return; the per-submission directory is fsynced after both files are created, and the intake store directory is fsynced after the per-submission directory is created. If the configured store root itself is new, its parent directory is fsynced. The supported run-bound intake call is inside lifecycle_lock; DurabilityError therefore preserves the lock and prevents subsequent operations on ambiguous partial intake.

Added successful-path assertions for raw-submission and receipt fsync plus store/submission-directory fsync. Added a failure-injection test for raw-submission fsync: the partial raw bytes remain as evidence, no receipt is created, the run lock remains, and subsequent intake is rejected.

Exact-head Push CI #47656831180 at test commit d42d43f1945e1c3663cd56df723a23505bc2f620 passed. Python and Node jobs SUCCESS; append-only intake, lifecycle, and mandatory witness-gate test steps SUCCESS. This remains local-filesystem prototype validation; no arbitrary network filesystem, parent-directory creation-chain, hardware cache, or physical power-loss guarantee is claimed. The legacy API without run_dir remains test-only and must not be used for a real pilot.


### 2026-12-06 — SEG-11 P1 audit archive and signed witness artifact durability

The durability review extended beyond lifecycle and intake writes. Audit ZIP export previously overwrote an existing output path and did not request file/directory fsync. It now creates archives exclusively, fsyncs the completed ZIP after the central directory is closed, then fsyncs its parent directory. If fsync fails, the archive remains as evidence and cannot be silently overwritten on retry.

Witness receipt creation already fsynced receipt and signature file descriptors, but did not fsync the output directories. It now fsyncs the receipt file and parent directory before writing the detached signature, then fsyncs the signature file and its parent directory. Any failure leaves existing artifacts in place for manual review; no automatic cleanup or replacement.

Added audit-export tests for exclusive output, archive/parent fsync calls, and archive-fsync failure preservation. Added witness tests for receipt/signature file and directory fsync plus signature-fsync failure preservation. Exact-head Push CI #47657124196 at test commit 5ac53f50ee46c7a9e9d1bb72a714d90dc1f0e5ff passed: Python and Node jobs SUCCESS; audit export, witness receipt, lifecycle, intake, and witness-gate test steps SUCCESS.

These checks request durability from the local filesystem; they do not establish hardware cache-flush compliance, WORM storage, independent remote witness retention, or physical power-loss recovery. The audit inventory is still unsigned; trust depends on the detached signed receipt and an independently authenticated public-key fingerprint.


### 2026-12-06 — SEG-11 P1 witness private-key permission gate

Witness receipt creation previously checked that the private-key path was a regular non-symlink file but did not enforce restrictive POSIX permissions. It now rejects a key when any group or other permission bit is set. Added a regression test that changes the test key to mode 0644, verifies rejection, and restores mode 0600.

Exact-head Push CI #47657262987 at test commit 38d6b7740d29201e526870a2408a382aba5acdf9 passed; Python and Node jobs SUCCESS, including witness receipt and mandatory witness-gate tests. This is a mode-bit check only: it does not prove ownership, hardware-backed storage, key provenance, revocation, or witness identity. Public-key fingerprint authentication remains out of band; private keys must remain outside Git and candidate/intake hosts.


### 2026-12-06 — SEG-11 P1 independently authenticated witness public-key pin

Adversarial trust review found that signature verification with a caller-supplied public key established only key possession, not authorization of that key as a trusted witness. The signed receipt's embedded fingerprint is self-consistent but is not itself a trust anchor. Added a mandatory independent fingerprint comparison to the witness-record gate and strict evaluator-unseal path. The caller must supply the lowercase SHA-256 fingerprint of the DER-encoded public key through an authenticated channel independent of the archive/receipt/key file. Strict unseal repeats this comparison immediately before evaluator release, rather than relying only on the fingerprint previously written into the local witness event. The CLI requires --expected-witness-public-key-sha256.

A first exact-head run, CI #47661456719, failed because the missing-pin test accidentally passed the expected fixture fingerprint. The failure is retained. The test was corrected and expanded with a final-unseal test proving that changing the externally supplied pin after WITNESS_RECEIPT_VERIFIED blocks release. Exact-head test commit c7e96cf96759f3f7a87aeaf0f5d7d09aa72b6a22 passed CI #47661532175; Python and Node jobs SUCCESS.

Rotation remains operator-controlled: authenticate and distribute the new fingerprint out of band, explicitly use it for new runs, and retain old public keys/fingerprints for historical verification. There is no machine-enforced revocation registry, validity interval, certificate chain, HSM, or witness identity directory. A revoked key is not automatically rejected if an operator deliberately supplies its old fingerprint; revocation must be enforced by the independent trust channel and operator procedure. No identity proof or production custody claim is made.



### 2026-12-06 — SEG-11 P1 isolated signed Witness Trust Policy primitive (CI pending)

Trust review identified the next gap after independently pinning the witness public key: witness authorization and revocation were still operator-only. Added a separate trust-policy verifier rather than immediately changing the working record/unseal lifecycle.

The policy binds:
- schema version;
- externally pinned generation and sequence;
- witness identity;
- lowercase SHA-256 fingerprint of the DER-encoded witness public key;
- ACTIVE or REVOKED status.

Verification requires four independent caller inputs: trust-root public-key fingerprint, exact policy-file SHA-256, expected generation, and expected sequence. The policy file is canonical JSON with one trailing newline and is verified with an RSA detached signature. The trust-root fingerprint is checked separately. A signature alone cannot prevent rollback; the externally authenticated policy digest is the decisive exact-version pin. Generation and sequence are additional consistency checks, not substitutes for the digest pin.

Added `authorize_new_evaluator_release()` as a separate authorization operation. It requires an already cryptographically verified receipt and a verified externally pinned policy, then matches both witness identity and public-key fingerprint. ACTIVE permits new release authorization; REVOKED denies it. Historical receipt signature verification remains independent and is not rewritten by later revocation.

Added isolated tests for valid policy, absent policy pin, byte tampering, old-policy replay, generation/sequence mismatch, wrong root pin, signature-length tampering, duplicate identities/keys, revoked-key release denial, and unknown fields. Added the test module to the SEG-11 CI workflow.

Important scope boundary: this is an isolated protocol primitive. It is not yet integrated into `record_witness_receipt()` or strict `unseal_for_evaluator()`; those still use the existing independent witness-key fingerprint pin. There is no policy issuance CLI, authenticated distribution channel, persistent monotonic-state service, root rotation/revocation protocol, or production trust infrastructure. Exact-head CI is pending. Do not infer a pass from the prior green CI runs.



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
experiments/segmentation11_p1_monotonic_policy_store.py now exposes formal `initialize()` and `advance()` methods that accept policy/signature/root-key paths plus independent pins. These methods invoke `verify_trust_policy()` internally; they no longer accept a caller-constructed `{"ok": true}` verification dictionary. The previous dictionary-based operations were renamed `_initialize_verified_policy()` and `_advance_verified_policy()` for synthetic fixture tests only. The monotonic-store test module now routes its synthetic state-machine tests through those private fixture helpers and adds regressions proving the public methods reject the old dictionary-shaped call and reject invalid signed artifacts.

Code commit `05bbb7be43dba3bda6023fdde51c49fbac14cfd9`; formal-boundary tests commit `6118047f8b66fff966daeff8d9f3242b45ca6b51`; synthetic test routing correction `8949fb76c16e0aa3f070b1b5b88f72c4fc1259d6`. CI run #47667894996 was triggered for the code commit: Node job passed; Python job was still running at the time of inspection. The later test commits have not yet been confirmed by an exact-head CI run. Do not mark this stage green until the final branch head is tested.

Scope boundary: this closes the obvious public store API acceptance of caller-forged verification dictionaries. It does not yet provide a transaction/lease spanning policy-head verification and the full witness evaluator-release decision, and the private fixture helpers remain callable by deliberate imports. The SQLite store is still a local reference adapter, not an independently authenticated remote monotonic service. Witness record/unseal integration remains pending.



## SEG-11 P1 — transactional policy-head lease and formal gate integration

The local SQLite monotonic policy store now exposes \`head_lease(expected_checkpoint_sha256=...)\`. It begins a \`BEGIN IMMEDIATE\` transaction, validates the full checkpoint event chain and current head against the independently pinned checkpoint digest, and yields an immutable state snapshot. The transaction remains open for the caller's complete decision critical section. Cooperating writers using the same database cannot advance the policy head until the lease exits. A normal exit revalidates the head and commits; an exception rolls back. This is a local SQLite writer-exclusion primitive, not a distributed lock or remote trust service.

The formal witness receipt API now requires a checkpoint database path and an independently pinned checkpoint digest in addition to all seven signed Trust Policy inputs. It acquires the run lifecycle lock first and the policy-head lease second. It verifies that the cryptographically verified policy generation, sequence, exact policy digest, and trust-root fingerprint match the leased checkpoint, performs ACTIVE witness identity/key authorization, and retains the lease until the \`WITNESS_RECEIPT_VERIFIED\` event has been appended.

The formal evaluator-unseal API has the same mandatory checkpoint inputs and lock order. It re-verifies the current signed policy under the lease, confirms the policy matches the leased checkpoint, rechecks ACTIVE witness identity/key authorization and the policy evidence bound into the witness event, and retains the lease through the final frozen-run revalidation and \`EVALUATOR_UNSEALED\` event append. The lifecycle CLI now requires \`--policy-checkpoint-database\` and \`--expected-policy-checkpoint-sha256\`; the formal CLI flow cannot use policy files without a monotonic checkpoint pin.

Tests added:
- immutable lease snapshot and rejection of mutation attempts;
- concurrent policy advance blocks while a lease is active, then proceeds after lease exit;
- exception rollback and writer-lock release;
- stale independent checkpoint rejection;
- formal witness record and evaluator unseal using real signed policy files and the checkpoint store;
- revocation advance is serialized behind an in-progress evaluator-unseal decision, so it cannot enter between ACTIVE authorization and the release event append.

Exact-head validation: Push CI #47668826874 (run 290), commit \`2b499161783906418ca4296e4f10d8a43b9f3b1f\), completed with Python SUCCESS and Node SUCCESS. All Python workflow steps passed, including lifecycle, witness receipt, mandatory witness gate, trust-policy and monotonic checkpoint suites. All Node steps passed, including golden vectors, independent offset verification and the one-million-value ES6 number corpus.

Failed intermediate runs were retained as evidence. Runs #47668615383 and #47668687087 exposed a lease-scope edit accidentally applied to the historical legacy unseal function; run #47668734168 exposed a test-fixture newline that was escaped twice and therefore produced invalid JSON. The code scope and fixture encoding were corrected before exact-head run #47668826874.

Limitations remain explicit: SQLite is only a local reference adapter; the lease excludes cooperating writers on the same database but is not a distributed or network-filesystem guarantee. The external checkpoint digest and trust-root fingerprint must be held in an independently authenticated channel. A party able to rewrite both the database and external pin can still defeat rollback detection. A crash after a committed database advance but before external anchor publication fails closed and requires manual reconciliation. This work does not create an independent witness organization, identity directory, HSM custody, dual-control root rotation, or production custody boundary. Legacy compatibility functions remain importable and are not a security sandbox. No real witness identity, human candidate, real corpus, qualification threshold or Final Held-out access is claimed.


### Formal checkpoint inputs are mandatory (exact-head CI PASS)

Added explicit API-boundary regressions proving that the formal \`record_witness_receipt()\` and \`unseal_for_evaluator()\` calls reject omission of either the monotonic checkpoint database or the independently pinned checkpoint digest, even when all signed Trust Policy inputs are present. This prevents a caller from using the formal gate while silently reverting to policy-file-only verification.

Test commit: \`baf7d2508cddaa8678233ea4f74341e107e0ea14\`. Exact-head Push CI #47669103520 (run 294): Python SUCCESS and Node SUCCESS. The mandatory witness gate step and all other Python and Node workflow steps passed.


## SEG-11 P1 — signed external monotonic anchor client protocol

Added experiments/segmentation11_p1_external_monotonic_anchor.py. This is a client-side protocol reference with an injected transport interface, not a deployed remote service. The client pins the anchor identity and RSA signing-key DER fingerprint independently; verifies exact canonical UTF-8 JSON bytes, detached RSA/SHA-256 signature and modulus-length signature shape; validates the exact response schema; and checks revision, policy sequence, checkpoint digest, status, and operation ID.

The HEAD read requires an independently supplied expected revision, policy sequence, and checkpoint digest. This rejects stale but cryptographically valid signed responses. CAS binds the expected head and next policy sequence/checkpoint digest. A successful result must be a signed COMMITTED receipt for exactly revision+1 and sequence+1; a stale comparison is a signed CONFLICT and fails closed.

The transport contract requires durable idempotency: operation ID, canonical request digest, and signed receipt must commit atomically with the head. Retrying the same request with the same ID returns the original receipt; reusing an ID with different request fields is rejected. If a response is lost, the caller retries the exact same request/ID, then performs a fresh signed HEAD read before assuming the receipt is still current.

Added a test-only fake atomic service and CI suite. Tests cover signed HEAD reads, independent pin mismatch, CAS success, signed conflict, idempotent retry, operation-ID misuse, response tampering, malformed signed envelopes, invalid sequence transitions, and two concurrent CAS writers with exactly one winner.

First protocol CI run #47670283683 failed because the client passed the transport's (envelope, signature) tuple as one argument to the verifier. This failure is retained. The client now unpacks the tuple before verification. Exact-head Push CI #47670428008 (run 304), commit 262d5d3848986feee796f6331926daef31a154b2: Python SUCCESS and Node SUCCESS; the new external anchor protocol suite and all existing SEG-11 suites passed.

Protocol contract: docs/SEG11_P1_EXTERNAL_MONOTONIC_ANCHOR_PROTOCOL.md. It defines service-side atomic CAS, idempotency, separate writer authentication, independent signing-key custody, bootstrap, backup/restore, and fail-closed recovery. A subsequent protocol review identified an additional critical requirement: a signed remote HEAD read followed by local evaluator unseal is not linearizable. Revocation could commit between those operations. Before external-anchor unseal integration, the service must provide an atomic append-release-decision operation conditioned on the exact anchor revision and policy head; revocation CAS and release-decision append must serialize in the same service-side order. This operation is specified in the protocol document but not implemented.

Not implemented: actual remote service/transport, client authentication, service-side durable storage or consensus, HSM-backed signing, key rotation, remote release-decision append, and integration into policy advancement or evaluator-key release. The fake service is a test double only. No production trust service or production unseal guarantee is claimed.

## SEG-11 P1 — external atomic evaluator release-decision client contract

Added `ExternalReleaseDecisionClient.append_release_decision()` to the external monotonic anchor client module and declared the corresponding transport method. A request is pinned to the exact expected anchor revision, policy sequence and checkpoint digest, and binds the run ID, frozen manifest SHA-256, witness identity, witness key fingerprint, fixed `EVALUATOR_KEY_RELEASE` decision type, and idempotency operation ID.

The client verifies the detached RSA/SHA-256 signature, exact canonical envelope bytes and field set, independently pinned anchor identity/signing key, exact request echo, positive counters, unchanged policy sequence/checkpoint, revision+1, and a decision digest recomputed over the bound decision fields. A signed conflict fails closed. The service contract requires the service to validate witness ACTIVE status against its authoritative signature-verified policy state and serialize this append with policy revocation/advance CAS in the same durable transaction or consensus order.

The fake service and adversarial tests cover revocation-before-decision denial, decision-before-revocation ordering, stale revision, idempotent retry, operation-ID reuse with altered request, receipt tampering, lost response after server commit followed by retry using the same operation ID, and concurrent release/revocation serialization. The fake is an in-memory test double only; its lock is not proof of distributed linearizability or durability.

Important evidence boundary: the client binds witness identity and public-key fingerprint but does not upload or independently verify witness receipt/archive bytes. The remote service must not claim independent evidence verification unless it implements that separately. A valid service receipt authenticates the service response, not the caller; writer authentication/authorization remains a separate required control.

Not yet implemented: actual remote service, durable append-only log/idempotency store, service-side policy signature verification and authoritative witness registry, authenticated transport/writer authorization, HSM custody, evidence verification, integration with policy advancement/frozen-run lifecycle, or actual evaluator-key release. If a service decision commits and the local process crashes, recovery must query/retry the same operation ID and verify the original receipt before continuing; the current client does not implement key-release recovery.


Implementation review correction: the first test-file update encoded a literal escaped newline in the import and did not insert the fake-service methods/test cases because the patch matcher used escaped rather than actual line breaks. This was detected by re-fetching and inspecting the committed source before claiming test execution. The import, fake service, and test methods were then inserted correctly in follow-up commits. Added explicit current-head revoked-witness denial and signed-but-incorrect decision-digest regressions. No CI success is claimed for this implementation yet; the GitHub Actions run lookup returned no run for the exact commits, and this connector does not expose a workflow-dispatch action. Exact-head CI remains pending and must be verified before treating the suite as passing.
