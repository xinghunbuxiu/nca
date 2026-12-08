# SEGMENTATION-11 — Reference Root-of-Trust Review 01

Date: 2026-12-06  
Status: DESIGN REVIEW / CORRECTION — no implementation, no human adjudication, no CI claim

## 1. Review outcome

The initial SEGMENTATION-11 design correctly states that reviewer agreement, distinct reviewer IDs, and qualification status do not establish truth. However, its proposed qualification-set procedure still contains an unresolved trust-root problem:

- The reference panel prepares the qualification answer key.
- Candidate adjudicators are then qualified by agreement with that key.
- The panel's own competence, independence, evidence access, and error rate have not been established by an external basis.

Therefore, the procedure can become circular: agreement with an unvalidated panel is treated as evidence of competence, while the panel's competence is justified by the same agreement structure. Recording panel qualifications and shared dependencies is necessary disclosure, but does not itself solve this problem.

**Correction:** SEGMENTATION-11 must not call panel consensus, expert agreement, or a qualification answer key "ground truth" unless the individual item has an independently inspectable anchor that supports that exact claim. In the absence of such an anchor, the strongest permissible result is a scoped, provenance-bearing *operational reference* or an unresolved judgment.

This review is append-only. It does not rewrite the original design or SEGMENTATION-10 ledger events.

## 2. Reference evidence classes

Every proposed qualification/reference item must declare exactly one primary evidence class, with supporting provenance:

### A. EXTERNALLY_ANCHORED / MECHANICALLY_CHECKABLE

An item whose expected outcome follows from a documented, independently inspectable constraint or source, rather than from the reference panel's preference.

Examples may include:
- a deterministic span-boundary task whose answer follows from an explicit machine-readable construction and task contract;
- a quoted source string or source-location fact that can be checked byte-for-byte against a committed source artifact;
- a protocol/schema conformance item with a deterministic validator.

Limits:
- The anchor validates only the property it actually entails. A byte-for-byte source match does not establish that a linguistic segmentation is semantically correct.
- Synthetic or mechanically generated items can test protocol execution and narrow task competence, but cannot by themselves establish competence on natural language.
- Anchor provenance, generation method, version, digest, and independent verification procedure must be retained.

### B. EXPERT_REVIEWED / NON-GROUND-TRUTH

An item whose interpretation depends on linguistic or domain judgment and for which no independent decisive anchor is available.

- Record each reviewer response, rationale, scope, evidence cited, and dependency disclosure.
- Agreement may be recorded as PANEL_CONSENSUS, but it remains expert-reviewed evidence, not truth.
- Candidate-adjudicator agreement with this panel may be reported descriptively; it must not be used as a truth-based qualification score.
- This class may support exploratory reliability studies only when the study explicitly states that the reference itself is uncertain and potentially correlated with the candidates.

### C. AMBIGUOUS / MULTI-VALID

An item for which two or more outputs are valid under the declared task/context, or for which the source itself permits multiple analyses.

- Store the admissible alternatives and the evidence/contract that makes each admissible.
- Score preservation of valid alternatives, not forced exact-match to one panel-selected answer.
- If the task contract cannot decide among alternatives, retain AMBIGUOUS; do not manufacture a single key.

### D. UNKNOWN / INSUFFICIENT-EVIDENCE

An item with missing context, inadequate provenance, contradictory evidence, or no defensible decision procedure.

- Expected response is abstention/UNKNOWN, not a guessed label.
- A panel vote cannot convert this class into a determinate reference.

## 3. Trust-root and dependency requirements

For every anchor or reviewer panel, record:

- source artifact and immutable digest;
- who created or supplied it, when, under which task contract;
- whether the source is primary, derived, synthetic, or copied from another source;
- verification method and what proposition that method actually verifies;
- reviewer training/material provenance, shared tools/models, shared upstream answers, organizational relationships where disclosed, and known coordination;
- conflicts of interest and any missing dependency information.

Different reviewer IDs are not evidence of independent judgment. Different organizations, machines, or keys are also not sufficient by themselves. Dependency disclosure improves auditability but cannot prove the absence of hidden common causes. When independence is unproven, mark it UNVERIFIED or CORRELATED/DEPENDENCY-UNKNOWN; do not count reviewers as independent samples.

A panel's own qualification must not be recursively justified by another unqualified panel. Where no external anchor exists, stop the truth-qualification chain and preserve the result as non-ground-truth expert judgment.

## 4. What adjudicator qualification may legitimately claim

Qualification must be decomposed by evidence class and task scope:

- **Protocol/mechanical competence:** ability to follow the exact annotation schema, preserve spans, cite evidence, detect missing context, and abstain correctly on externally checkable fixtures.
- **Scoped task performance:** measured performance on items with independent anchors, only for the language, task definition, context policy, and protocol version represented by those items.
- **Expert-judgment concordance:** descriptive agreement with an expert-reviewed panel on non-ground-truth items. This is not an accuracy estimate and cannot establish correctness.
- **Ambiguity handling:** ability to retain multiple valid outputs and avoid false certainty.
- **Unknown handling:** ability to abstain when evidence is insufficient.

A pass on synthetic/mechanical fixtures must never be generalized to natural-language adjudication competence. A qualification record must state the exact claim it supports and the claims it does not support.

## 5. Statistical and threshold discipline

The initial design requires pre-registered thresholds and uncertainty intervals but does not yet specify how sample size or precision is justified. No arbitrary minimum sample count or accuracy threshold should be inserted merely to make implementation convenient.

Before collecting candidate answers, the protocol must freeze:
- the target estimand for each metric and evidence class;
- acceptable interval width or decision error, with rationale;
- the confidence/coverage method and treatment of clustered items;
- sampling design and item-family coverage;
- handling of class imbalance, ambiguous items, and missing responses;
- stopping rule and the state used when precision is inadequate.

Sample size must be derived from the chosen precision/power objective and sampling assumptions. If those assumptions cannot be defended, report EXPLORATORY or INSUFFICIENT_EVIDENCE rather than PASS. Correlated items from the same source/context family must not be treated as independent observations.

Do not aggregate externally anchored, expert-reviewed, ambiguous, and unknown items into one accuracy score.

## 6. Revised status vocabulary

The original SEGMENTATION-11 statuses remain useful but need evidence qualifiers. Recommended model:

- UNVERIFIED_EXTERNAL_RESPONSE
- QUALIFIED_PROTOCOL_OPERATOR (mechanical/schema scope only)
- QUALIFIED_SCOPED_ADJUDICATOR (only for explicitly named externally anchored task scope)
- EXPERT_REVIEWED_OPERATIONAL_REFERENCE (not ground truth)
- ADJUDICATED_OPERATIONAL_REFERENCE (only after a declared, auditable procedure; not universal truth)
- PANEL_CONSENSUS_NON_GOLD
- AMBIGUOUS
- CONFLICT
- UNKNOWN
- INSUFFICIENT_QUALIFICATION_EVIDENCE

Every promotion event must bind the evidence class, anchor/provenance digest, task contract version, context scope, reviewer dependency disclosure, and prior immutable event IDs. No promotion may erase the original response or imply a broader scope than its evidence supports.

The term ADJUDICATED_REFERENCE in the initial design must be interpreted as an operational reference limited to its declared scope, not as ground truth. Prefer the explicit name ADJUDICATED_OPERATIONAL_REFERENCE in any future schema.

## 7. Leakage and circularity controls

In addition to the original SEGMENTATION-11 leakage checks:

1. Qualification items and target items remain disjoint by source, context family, and near-duplicate lineage.
2. Candidate adjudicators do not see anchors, peer answers, panel deliberations, or target outcomes.
3. Reference builders do not see candidate answers before freezing anchor records and the protocol.
4. Qualification evaluators do not use target outputs to select, revise, or validate qualification items.
5. No item may be used both to construct a panel's answer key and to claim independent validation of that same panel.
6. The evaluator must label which metrics are anchor-based and which are merely panel-concordance statistics.
7. A dependency graph must be retained for sources, reviewers, tools/models, and derived artifacts; unknown edges remain explicitly unknown.
8. No SEGMENTATION-06 posterior update is allowed from panel consensus or non-ground-truth expert judgment.

These are process controls, not proof against collusion, hidden dependencies, compromised hosts, or dishonest provenance declarations.

## 8. Revised decision

SEGMENTATION-11 remains DESIGN ONLY. The initial design's reference-panel step is not sufficient to establish a trustworthy answer key. The next implementation must not begin until a separate, small protocol amendment specifies:

- a typed reference-item schema with the four evidence classes above;
- anchor provenance and proposition-level scope;
- a dependency disclosure graph with UNKNOWN as a first-class state;
- separate reporting for anchor-based performance and expert-panel concordance;
- a pre-registration method for precision/sample-size decisions;
- explicit non-transfer rules from synthetic protocol competence to natural-language adjudication.

If no defensible external anchors can be obtained for a linguistic claim, that claim remains expert-reviewed operational judgment or UNKNOWN. The system must not invent certainty to satisfy a pipeline.

## 9. Boundaries preserved

- SEGMENTATION-10 ledger semantics and historical events are unchanged.
- No real human feedback was collected or promoted.
- No source reliability posterior or SEGMENTATION-06 calibration was changed.
- No production learner, segmentation policy, or cognitive architecture was changed.
- Final Held-out remains sealed.
- No implementation or CI PASS is claimed.

