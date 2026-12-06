# SEGMENTATION-11 — Adjudicator Qualification and Reference Promotion Protocol

Date: 2026-12-06  
Status: DESIGN ONLY — no implementation, no real adjudicator data, no calibration update

## 1. Research question

Under what bounded conditions may an answer recorded in the SEGMENTATION-10 append-only adjudication ledger be treated as an adjudicated reference for a later calibration experiment?

SEGMENTATION-10 proves that an answer can be bound to a committed inquiry and preserved without overwriting disagreement. It does **not** prove that an adjudicator is competent, independent, unbiased, or correct. This experiment must not turn distinct reviewer IDs or reviewer agreement into truth.

## 2. Explicit non-goals

- No claim of objective or universal linguistic truth.
- No promotion based solely on majority vote, reviewer count, or distinct account IDs.
- No use of target responses to qualify an adjudicator or update that adjudicator's qualification.
- No automatic change to SEGMENTATION-06 source-reliability posteriors.
- No access to Final Held-out observations or labels.
- No silent rewrite or deletion of SEGMENTATION-10 events.
- No production learning/fusion changes in this design stage.

## 3. Evidence classes

Every answer must retain one of these distinct statuses:

1. UNVERIFIED_EXTERNAL_RESPONSE: an answer exists in the append-only ledger, but the responder is not qualified for this task protocol/version.
2. QUALIFIED_ADJUDICATOR_RESPONSE: the responder passed the pre-registered qualification gate for the exact task protocol/version. This is still an attributed judgment, not truth.
3. ADJUDICATED_REFERENCE: a reference decision produced by the independent reference procedure below. It may be used only for the explicitly scoped calibration task/version.
4. CONFLICT: qualified adjudicators disagree and the reference procedure does not resolve the case.
5. UNKNOWN: insufficient evidence, UNSURE, incomplete context, or an unresolved ambiguity.

A status transition is a new immutable event referencing the prior event and inquiry-manifest digest. Historical status is never overwritten.

## 4. Qualification-set construction

- Build a qualification set separate from Train, Validation, Target, and Final Held-out.
- Each item contains raw text, exact context window, task definition, and a stable item ID; it contains no answer key in the adjudicator packet.
- The reference panel prepares the answer key before qualification begins. Items with unresolved segmentation alternatives are explicitly multi-answer or marked AMBIGUOUS; they are not forced into a single label.
- Keep source documents and near-duplicate/context-family IDs disjoint from the target evaluation families.
- Include positive, negative, ambiguous, incomplete-context, and adversarially misleading cases. Do not make the set entirely easy or class-balanced by assumption.
- Commit the qualification-set manifest and answer-key digest before sending packets. The answer key remains inaccessible to the candidate adjudicator and target worker.
- Version the task protocol, annotation guide, context-window policy, and answer schema together. A protocol change invalidates qualification until re-evaluated.

## 5. Reference procedure

1. Two independently assigned reviewers label each qualification item without seeing one another's answer or source-system outputs.
2. Exact agreement is recorded as PANEL_AGREEMENT, not automatically as truth.
3. Disagreement is sent to a third reviewer or a documented resolution session. If the evidence still supports multiple segmentations, retain AMBIGUOUS; if evidence is inadequate, retain UNKNOWN.
4. The reference record stores the raw item digest, protocol version, reviewer event IDs, decision rationale, and resolution event. It does not erase the original responses.
5. The reference panel's own competence and shared training/material dependencies must be documented. Panel agreement is not evidence of independence if reviewers share an upstream answer source.

## 6. Adjudicator qualification gate

Qualification is scoped to (adjudicator_id, task_protocol_version, language/task_scope).

The evaluator reports, at minimum:
- number of independently referenced items answered;
- exact-label agreement on unambiguous items;
- ambiguity-preservation rate on multi-answer items;
- false-certainty rate on UNKNOWN / insufficient-context items;
- per-class confusion counts;
- abstention rate;
- uncertainty interval for each reported rate;
- source/context-family coverage.

Do not use a single aggregate accuracy number to hide failure on ambiguity or unknown rejection. The threshold must be pre-registered before the qualification answers are revealed. Threshold selection is a protocol decision, not something tuned against target outcomes. If the sample is too small to support a stable estimate, status is INSUFFICIENT_QUALIFICATION_SAMPLE, not PASS.

Qualification expires when the protocol version or task scope changes. Drift review may suspend qualification, but target labels cannot be used to silently recalibrate it.

## 7. Promotion rules for SEGMENTATION-10 ledger events

- A ledger event is eligible for consideration only if its inquiry manifest is valid and its answer schema is valid.
- An unqualified responder's event remains UNVERIFIED_EXTERNAL_RESPONSE.
- A qualified responder's event may be marked QUALIFIED_ADJUDICATOR_RESPONSE; it is not by itself an ADJUDICATED_REFERENCE.
- ADJUDICATED_REFERENCE requires the separate reference procedure and a resolvable case. Single-reviewer answers, panel disagreement, UNSURE, incomplete evidence, and unresolved multi-valid segmentation remain non-reference.
- Reference promotion is append-only and scoped to the exact task protocol/version and target context. No feedback transfers to another occurrence merely because the surface string matches.
- No reference label may be used to update source calibration until a later, separately reviewed calibration-ingestion experiment defines that boundary.

## 8. Leakage and process boundaries

The qualification worker receives only blind qualification packets. The answer-key evaluator receives candidate answers and private reference records through a separate channel and returns aggregate metrics only. The target worker receives neither qualification answers nor answer keys. The orchestrator is trusted; process separation is not an OS sandbox and does not protect against same-UID inspection or host compromise.

Enforce and test:
- qualification item IDs and context-family IDs are disjoint from target IDs/families;
- answer keys never enter adjudicator or target payloads;
- candidate adjudicators never receive peer answers;
- target outcomes never enter qualification metrics;
- qualification results are immutable and tied to protocol version;
- every promotion event references its original ledger event and inquiry manifest.

## 9. Required adversarial cases

- qualified reviewer gives a confidently wrong answer;
- unqualified reviewer agrees with a qualified reviewer;
- two reviewers share the same upstream answer source;
- one reviewer answers UNSURE;
- reviewers disagree on a genuinely multi-valid segmentation;
- context is truncated so the correct decision is UNKNOWN;
- same surface appears in two contexts with different valid boundaries;
- qualification sample is too small or omits a class;
- protocol version changes after qualification;
- qualification answer-key digest or event chain is tampered with;
- target labels are injected into qualification payloads;
- reviewer identity is duplicated under multiple IDs.

Expected result: no false promotion to ADJUDICATED_REFERENCE; unresolved cases remain CONFLICT, AMBIGUOUS, or UNKNOWN.

## 10. Acceptance criteria for a future implementation

- Deterministic fixture and evaluator; no real user data required.
- All statuses and transitions are schema-validated and append-only.
- Qualification is task/version scoped and cannot be inferred from identity count.
- Thresholds are frozen before evaluator access to answers.
- Aggregate metrics include class-wise errors and uncertainty, not only accuracy.
- Leakage tests prove target labels are absent from qualification and target worker payloads.
- Adversarial tests cover every case in Section 9.
- CI runs focused tests and the deterministic evaluator; raw result artifact is retained and hash-recorded.
- No final-heldout access; no SEGMENTATION-06 calibration update.

## 11. Bounded conclusion

A successful gate would establish only that the qualification and reference-promotion protocol enforces its declared data and status boundaries on deterministic fixtures. It would not establish that adjudicators are objectively correct, statistically independent, unbiased, or reliable outside the tested scope.

## 12. Next step

Review this protocol for circularity and leakage before implementation. If accepted, implement the qualification-set manifest and reference-panel evaluator as isolated research components. Keep SEGMENTATION-10 ledger semantics unchanged and keep Final Held-out sealed.
