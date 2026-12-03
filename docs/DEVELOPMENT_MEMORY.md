[object Object]

## NCA-2.0v durable rule — authenticated records are not independent actors

- A valid signature authenticates bytes under a key; it does not establish the real-world identity, beneficial controller, observation truth, or independence of the key holder.
- Two distinct source IDs and two valid collector/witness signatures may still be controlled by one actor.
- A valid ledger checkpoint, gossip receipt, receipt-head attestation, or finite-root anchor authenticates a statement/view under enrolled keys; it does not prove separate administration or independent upstream acquisition.
- Test the information boundary by building one canonical evidence package and reusing byte-identical verifier inputs under different evaluator-only hidden actor/dependency maps.
- The verifier must produce identical outputs for observationally identical worlds and keep independence_proven=false. Hidden actor mappings and truth labels must never enter decision code.
- Report protocol-validation coverage separately from independence-verification coverage. A protocol can validate successfully while independence remains entirely unverified.
- Do not add another evidence channel or modify production fusion/learning as a substitute for missing information.


## NCA-2.0v durable measured result — authenticated layers do not prove independence

- Exact tested HEAD db0ef5bad84a90f079f38de37c9114e4ccd8340f passed Push CI #46878144407: 363 full tests, 10 focused tests, and 10/10 evaluator assertions.
- Parsed artifact #15602680410. Byte-identical verifier input pair rate 100%; normalized output invariance 100%; all six protocol layers validate.
- Protocol validation coverage is 100%, while independence verification coverage is 0%. All 6/6 explicit independence flags remain false; false-independence assertion count is zero. Observation/truth/rollback assertion count is also zero.
- A valid signature, co-signed event, ledger checkpoint, gossip receipt, receipt-head attestation, and finite trust-root anchor authenticate their declared records; they do not reveal who controls the keys or whether upstream acquisition is independent.
- The result is one deterministic paired-world information-boundary demonstration, not a statistical estimate of real-world independence. Keep hidden governance/dependency maps outside verifier inputs. No production modules changed.


## NCA-2.0v validation closure and next research guardrail

- The final documentation HEAD ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa passed both Push CI #46879022490 and PR CI #46879031874, 77/77 steps each, with 363 full tests and 10 focused tests each.
- Push and PR result artifacts #15602258352 and #15601599770 were downloaded and parsed. Their embedded JSON is byte-identical; SHA-256 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf.
- NCA-2.0v is validated as an information-boundary demonstration: protocol validation 100%, independence verification 0%, 6/6 independence flags unproven, zero false-independence assertions. This does not establish real-world independence or generalization.
- Next research should test verifier-initiated acquisition challenges under explicit threat tiers, not add a third vote channel. Hidden actor/dependency truth must remain evaluator-only; byte-identical visible transcripts must produce identical outputs. Cases outside the verifier's trust boundary remain UNKNOWN.
- PR #34 and PR #36 remain open and unmerged unless the user explicitly approves merging.


## NCA-2.0w durable guardrails

- Current witness nonce replay checks are batch-scoped. Do not describe them as verifier-issued freshness or durable cross-session replay prevention.
- Verifier-generated unpredictable nonces can establish freshness/request binding only under verifier-key, nonce, and challenge-registry assumptions; they do not establish independent actors, acquisition, or error sources.
- Commit-before-reveal constrains simple post-reveal copying under timing assumptions, but cannot defeat one controller coordinating all participants.
- Shared upstreams can produce correlated/identical observations under fresh challenges. Declared shared upstream may be flagged; undeclared opaque common feeds remain UNKNOWN.
- Distinguish freshness, response integrity/binding, declared identity separation, device/organization attestation, acquisition independence, and error independence. Do not collapse them into one score.
- Hidden controller/upstream truth remains evaluator-only; byte-identical visible transcripts must yield identical verifier outputs.
- Existing cognition components are narrow and separate: numeric concept clustering, one-feature supervised rules, bounded incremental rule revision, template-based Chinese fact memory, and two explicit inference rules. They are not yet an integrated general cognitive model.
- Child-friendly story seeds must preserve scientific limitations rather than exaggerate protocol results.


## NCA-2.0x integration guardrails

- Keep the first cognition cycle auditable and narrow: explicit parse -> sourced fact -> explicit proof path -> counter-evidence -> CONFLICT/UNKNOWN -> persisted event history.
- Unsupported or uncertain sentences must not become facts. Never overwrite conflicting evidence to force a single answer.
- Snapshot/restore must preserve fact provenance and contiguous event order.
- The first integration does not induce general rules from unrestricted text; numeric concept clustering and supervised feature-rule induction remain separate until a justified representation bridge is tested.
- Child-facing growth-book stories should show actual observed experiments, mistakes, revisions, and UNKNOWN honestly; do not anthropomorphize a capability the system does not have.


## NCA-2.0z durable guardrails — evidence lifecycle

- Evidence withdrawal/correction must never silently erase historical observations. Preserve immutable records and append explicit lifecycle events.
- Retraction is scoped to one evidence ID. Never retract all matching propositions or erase another source's record as a side effect.
- A correction must validate the replacement before mutating history; unsupported replacement leaves the ledger byte-for-byte unchanged.
- Mark old evidence SUPERSEDED and link it to the replacement; keep source, original statement, reason, and event order.
- Inference uses only ACTIVE evidence, while audit/history views retain ACTIVE, RETRACTED, and SUPERSEDED records.
- Explicit human/source correction is not autonomous truth discovery. Do not infer that the latest claim is true merely because it is newer.
- Keep the prototype isolated until tests and adversarial cases justify integration. No production fusion/learning changes as a shortcut.
- Child-facing growth stories should show actual correction history without claiming the system independently discovered truth.


## NCA-2.0z measured validation memory — exact HEAD 30c2afb

- Push CI #46903861838 and PR CI #46903878943 both passed at exact HEAD `30c2afb86a2ad8b8337cd3a8b3ffdfb297e4978d`.
- Push artifact #15617941355 and PR artifact #15616194513 contain byte-identical embedded evaluator JSON (1,014 bytes; SHA-256 `fc5198dcaf76e76e6e96e50642532e53d4bcd79002548aaa7f43b91c0a2e5608`).
- Six of six evaluator assertions passed. Totals: 4 historical records, 2 active, 2 closed, 5 lifecycle events.
- Durable invariant: a supersession link must point to an existing later evidence record. A backward link is invalid even if coupled event fields are tampered consistently.
- Test-quality lesson: do not assume inference emits one proof path; validate semantic properties across all paths. For tamper tests, change coupled fields only when isolating the intended invariant, otherwise an earlier validator may correctly reject the fixture.
- Keep distinctions explicit: append-only application-level history is not tamper-proof storage; a human/source correction is not autonomous truth discovery; source labels do not prove source independence.
- Next attack surface: rejected-observation events, strict event schemas, malformed fact payloads, duplicate/reordered/extra events, longer correction chains, and restore after mixed retract/correct transitions.
## Permanent experiment-history rule

- Treat every NCA experiment as a durable research artifact, including failures, negative results, inconclusive results, superseded hypotheses, and invalid test fixtures.
- Never delete or overwrite an earlier result to make the current narrative cleaner. Give new runs distinct identities; use dated amendments for corrections and retain the original evidence.
- Record exact code SHA, inputs/fixture hashes, method, environment, commands, raw logs/results, CI IDs, artifact SHA-256, failure classification, limitations, and reproduction steps.
- Classify implementation defects separately from test-oracle/fixture defects, environment failures, and scientific/hypothesis failures. A malformed fixture is not evidence of a system defect; a later passing run does not erase the earlier failure.
- Child-facing growth-book content must be based on actual archived experiments and show attempts, mistakes, corrections, and uncertainty honestly.
- Canonical policy: docs/EXPERIMENT_ARCHIVE_STANDARD.md.
- NCA-2.0z exact HEAD f7e539239fbb22387a26bcedd3a99b311afa861f passed Push CI #46905629023 and PR CI #46905642558; evaluator artifacts matched byte-for-byte (1,014 bytes; SHA-256 fc5198dcaf76e76e6e96e50642532e53d4bcd79002548aaa7f43b91c0a2e5608). Four new strict-event-validation adversarial tests are included.
## 2026-12-02 — permanent event-order failure lesson

- NCA-2.0z-EVENT-ORDER-01 is recorded at experiments/NCA-2.0z-EVENT-ORDER-01/README.md.
- PR CI #46912191184 on b929f85 failed 1 of 417 tests: restore accepted out-of-order observation payloads despite contiguous event sequence numbers. This was a real implementation defect, not a fixture error.
- Correction commit 47d65632f64e9082d82bc5ecc8908d68b404e2b8 enforces sequential evidence introduction and active-state lifecycle replay. Its Push/PR verification runs #46912456808 and #46912470708 were pending at record time.
- Preserve the failed run and its diagnosis even if the fix passes. Future lifecycle validation must replay transitions, not merely inspect final record states and event sequence counters.
## 2026-12-02 — event-history completeness boundary

- NCA-2.0z-EVENT-HISTORY-02 is archived at `experiments/NCA-2.0z-EVENT-HISTORY-02/README.md`.
- Restore should reject duplicate lifecycle transitions and omitted introductions needed to explain retained evidence records.
- Restore cannot detect deletion of a rejected-only event from a plain snapshot because no record remains to expose the omission. This is an integrity limitation, not a parser or inference defect.
- A future tamper-evidence stage needs a hash chain plus an externally retained checkpoint/anchor. A self-contained local chain alone cannot prove completeness if both data and chain head can be rewritten.
- Preserve the characterization test and its limitation; do not turn it into an expected rejection without implementing and validating an external integrity mechanism.


## NCA direction-audit guardrail — keep infrastructure subordinate to cognition

- Architecture authority remains one central cognitive core; memory, retrieval, compute, execution, provenance, and verification are subordinate capabilities, not peer decision-makers.
- Evidence lifecycle, signatures, ledgers, key rotation, and trust registries protect the inspectability/integrity of evidence records. They do not themselves demonstrate learning, understanding, inference, or model capability.
- After a bounded infrastructure experiment closes, return to a cognitive acceptance question. Do not expand cryptographic/key-management work without a concrete threat that blocks a required cognitive experiment.
- The next mainline step is design-first: specify how validated evidence lifecycle operations affect the existing CognitiveCycle, including re-inference, proof provenance, conflict/UNKNOWN, and snapshot/restore. Keep production modules unchanged until acceptance criteria and adversarial cases are reviewed.
- Keep numeric concept discovery and symbolic Chinese fact reasoning separate until an explicit, testable representation bridge is justified. Do not imply large-scale training readiness or a completed core model.
- Every capability claim must be supported by held-out and adversarial measurements; report accuracy, coverage, calibration, generalization, robustness, efficiency, and synthetic-data limitations independently where applicable.
- Preserve failures, negative results, test-oracle defects, fixture defects, and corrections as permanent research history. Child-facing growth stories must be derived from those records without exaggeration.
