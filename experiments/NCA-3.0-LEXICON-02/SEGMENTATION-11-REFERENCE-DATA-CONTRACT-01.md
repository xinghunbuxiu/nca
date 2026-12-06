# SEGMENTATION-11 — Reference and Qualification Data Contract 01

Date: 2026-12-06  
Status: PROTOCOL DESIGN — schema proposal only; no implementation, no human data, no CI claim

## 1. Purpose and governing rule

This contract translates the SEGMENTATION-11 root-of-trust review into typed, auditable records. It is intentionally narrower than a general annotation platform.

The system must preserve the distinction between:
- an observation or answer;
- evidence supporting a proposition;
- a reviewer judgment;
- an operational reference decision;
- a measured qualification claim.

No record type may silently convert one category into another. In particular, a panel vote is not an anchor, an anchor is not broader than the proposition it verifies, and a qualification result is not portable beyond its declared task scope.

All records are immutable once committed. Corrections are new records referencing prior record IDs and digests.

## 2. Canonical enums

### 2.1 Evidence class

- EXTERNALLY_ANCHORED
- EXPERT_REVIEWED_NON_GOLD
- AMBIGUOUS_MULTI_VALID
- UNKNOWN_INSUFFICIENT_EVIDENCE

### 2.2 Anchor kind

- MECHANICALLY_CHECKABLE
- PRIMARY_SOURCE_ATTESTATION
- FORMAL_TASK_CONTRACT
- SYNTHETIC_FIXTURE

An anchor kind describes the verification mechanism, not its strength by itself. SYNTHETIC_FIXTURE can support protocol-conformance claims only unless a separate argument establishes a broader proposition.

### 2.3 Dependency state

- DISCLOSED_SHARED
- DISCLOSED_SEPARATE
- UNKNOWN
- NOT_APPLICABLE

DISCLOSED_SEPARATE means only that no shared dependency was disclosed or detected under the stated inspection procedure. It is not proof of statistical independence.

### 2.4 Reference decision state

- ANCHORED_OPERATIONAL_REFERENCE
- EXPERT_REVIEWED_OPERATIONAL_REFERENCE
- PANEL_CONSENSUS_NON_GOLD
- AMBIGUOUS
- CONFLICT
- UNKNOWN
- INSUFFICIENT_EVIDENCE

The word OPERATIONAL is mandatory in any reference label that is not an independently verified universal fact. No state in this contract is named GOLD.

### 2.5 Qualification dimensions

- PROTOCOL_SCHEMA_COMPLIANCE
- ANCHORED_TASK_PERFORMANCE
- EXPERT_PANEL_CONCORDANCE
- AMBIGUITY_PRESERVATION
- UNKNOWN_ABSTENTION

A qualification record reports each dimension separately. EXPERT_PANEL_CONCORDANCE is descriptive and cannot independently produce QUALIFIED_SCOPED_ADJUDICATOR.

## 3. Core record contracts

The following are logical schemas, not a committed JSON Schema or runtime implementation. Fields marked required must be present; optional fields must be explicit null/omitted according to the eventual serialization standard. All identifiers are stable opaque IDs. All digests use SHA-256 over canonical serialized bytes; canonicalization version must be recorded.

### 3.1 ReferenceItem

Required:
- schema_version
- reference_item_id
- task_protocol_id
- task_protocol_version
- language_scope
- task_scope
- raw_text_digest
- context_digest
- source_artifact_ids[]
- context_family_id
- evidence_class
- expected_response_contract
- admissible_output_set_digest OR expected_abstention_reason
- created_at
- record_digest

Rules:
- Raw text and context may be stored in a separately access-controlled artifact; the item binds their exact digests.
- EXTERNALLY_ANCHORED requires one or more AnchorRecord IDs and a proposition_scope.
- EXPERT_REVIEWED_NON_GOLD requires reviewer judgment records; it must not contain a truth-bearing answer_key field.
- AMBIGUOUS_MULTI_VALID requires at least two explicitly admissible alternatives or a documented rule explaining the open-ended admissible set.
- UNKNOWN_INSUFFICIENT_EVIDENCE requires an abstention reason and must not contain a forced single expected label.
- The item cannot be reused across qualification and target partitions, including near-duplicate/context-family lineage.

### 3.2 AnchorRecord

Required:
- anchor_id
- anchor_kind
- source_artifact_id
- source_digest
- source_origin_class (PRIMARY, DERIVED, SYNTHETIC, COPIED, UNKNOWN)
- creator_or_supplier
- created_at
- task_protocol_id/version
- proposition_scope
- verification_method
- verification_procedure_version
- verification_result
- verifier_identity_or_tool
- verifier_dependency_state
- known_dependency_ids[]
- limitations[]
- record_digest

Rules:
- proposition_scope must be a precise statement of what the anchor verifies.
- verification_result is limited to PASS, FAIL, INDETERMINATE; it is not a free-form correctness score.
- A source-string digest match proves source-string identity, not semantic correctness of segmentation.
- A schema validator proves schema conformance, not whether the annotation is linguistically right.
- A synthetic fixture can support protocol-mechanical competence only by default.
- An anchor whose origin or dependency is UNKNOWN remains usable only with that uncertainty disclosed; it cannot be described as independently sourced.

### 3.3 ReviewerJudgment

Required:
- judgment_id
- reference_item_id
- reviewer_id
- reviewer_scope_claim
- task_protocol_id/version
- submitted_output_digest
- rationale_digest
- cited_evidence_ids[]
- dependency_node_ids[]
- confidence_expression (optional, explicitly subjective)
- abstention_state
- submitted_at
- record_digest

Rules:
- Reviewer judgments are immutable and individually visible to the authorized evaluator only after blind collection closes.
- Reviewer identity is not an independence assertion.
- Confidence is not treated as calibrated probability unless separately calibrated against anchored items under a pre-registered method.
- A reviewer may return multiple admissible alternatives, CONFLICT, or UNKNOWN according to the response contract.

### 3.4 DependencyNode and DependencyEdge

DependencyNode required:
- dependency_node_id
- node_kind (PERSON, ORGANIZATION, MODEL, TOOL, DATASET, SOURCE_ARTIFACT, TRAINING_MATERIAL, PROCESS)
- declared_identity
- provenance_digest
- disclosure_completeness (COMPLETE, PARTIAL, UNKNOWN)
- record_digest

DependencyEdge required:
- edge_id
- from_node_id
- to_node_id
- relation_kind (TRAINED_ON, DERIVED_FROM, COPIED_FROM, USED_TOOL, SHARED_UPSTREAM, EMPLOYED_BY, COORDINATED_WITH, OTHER)
- evidence_basis
- dependency_state
- observed_or_declared
- record_digest

Rules:
- Missing edges are not interpreted as proof of no dependency.
- PARTIAL or UNKNOWN disclosure must remain visible in all reports.
- A graph inspection may identify disclosed/common dependencies; it cannot prove the absence of hidden common causes.
- Do not calculate an effective independent reviewer count unless a defensible dependence model is separately specified. Default output is reviewer count plus dependency caveat, not an independence-adjusted count.

### 3.5 ReferenceDecision

Required:
- reference_decision_id
- reference_item_id
- evidence_class
- decision_state
- accepted_output_set_digest (nullable only for states that do not accept outputs)
- anchor_record_ids[]
- reviewer_judgment_ids[]
- resolution_method
- resolution_protocol_version
- dependency_graph_digest
- scope_statement
- limitations[]
- prior_event_ids[]
- created_at
- record_digest

Rules:
- EXTERNALLY_ANCHORED items may become ANCHORED_OPERATIONAL_REFERENCE only for propositions entailed by their anchors.
- EXPERT_REVIEWED_NON_GOLD items may become EXPERT_REVIEWED_OPERATIONAL_REFERENCE or PANEL_CONSENSUS_NON_GOLD; they never become anchor-based truth by agreement.
- AMBIGUOUS items preserve the full admissible set.
- CONFLICT and UNKNOWN are terminal for the current evidence packet unless new evidence arrives as a new event.
- A third reviewer or resolution meeting is a process step, not a trust root. Its result remains expert-reviewed unless independently anchored.
- No promotion changes or deletes earlier judgments.

### 3.6 QualificationProtocol

Required:
- qualification_protocol_id
- protocol_version
- task_scope
- language_scope
- eligible_evidence_classes[]
- dimensions[]
- sampling_frame_digest
- partition_manifest_digest
- metric_estimands[]
- interval_method
- clustering_unit
- precision_or_power_objective
- decision_thresholds
- stopping_rule
- preregistered_at
- preregistration_digest

Rules:
- All thresholds, estimands, interval methods, item-family handling, and stopping rules are frozen before candidate responses are unblinded.
- If no defensible sample-size/precision basis exists, protocol status is EXPLORATORY_ONLY.
- Do not use a convenient fixed count as a universal qualification minimum.
- Metrics must be stratified by evidence class and qualification dimension.

### 3.7 QualificationResult

Required:
- qualification_result_id
- adjudicator_id
- qualification_protocol_id/version
- evidence_class
- dimension
- numerator_and_denominator
- estimate
- uncertainty_interval
- interval_method
- item_family_coverage
- dependency_caveat
- decision_state (PASS_SCOPED, FAIL_SCOPED, INSUFFICIENT_EVIDENCE, EXPLORATORY_ONLY)
- claim_scope
- prohibited_generalizations[]
- evaluated_at
- result_digest

Rules:
- A result based on SYNTHETIC_FIXTURE may qualify protocol/schema operation only.
- EXPERT_PANEL_CONCORDANCE never independently yields PASS_SCOPED for correctness.
- A combined summary may not hide a failed dimension or pool unlike evidence classes.
- QUALIFIED_SCOPED_ADJUDICATOR is permitted only when the pre-registered anchored-task dimensions meet the declared decision rule and the interval/coverage requirements are satisfied.
- Insufficient precision is not PASS and is not FAIL; it is INSUFFICIENT_EVIDENCE.

## 4. Qualification claim boundaries

Allowed examples:
- "Passed schema/span integrity checks for protocol vX on synthetic fixtures."
- "Observed anchored-task performance for language/task scope Y, protocol vX, with stated interval and family coverage."
- "Concordance with panel P on expert-reviewed non-gold items; no correctness claim."

Disallowed examples:
- "This reviewer is reliable in Chinese."
- "The panel established ground truth because all reviewers agreed."
- "Synthetic fixture score proves natural-language segmentation competence."
- "Different reviewer IDs establish independent evidence."
- "A qualification result for one task/version transfers to another task/version."

Every public qualification claim must include the claim scope, evidence class, interval, sample-family coverage, and explicit non-transfer statement.

## 5. Metric and sample planning contract

The protocol must pre-register, per evidence class and dimension:
- estimand and denominator definition;
- item sampling frame and inclusion/exclusion rules;
- context/source-family clustering unit;
- uncertainty interval method and assumptions;
- target interval width or power/decision objective;
- threshold rationale and asymmetric error costs where relevant;
- missing-response and abstention treatment;
- sequential stopping rule, if any.

The evaluator must not pretend that repeated items from one source family are independent. Where cluster count is too small for the chosen interval method, return INSUFFICIENT_EVIDENCE or EXPLORATORY_ONLY.

No numeric threshold or sample size is frozen in this design because the estimand, sampling frame, and acceptable precision have not yet been selected and justified. This is intentional, not an implementation omission.

## 6. Append-only event and promotion contract

Every state change is a new event containing:
- event_id and event_type;
- prior_event_ids;
- subject record ID and digest;
- protocol/version;
- evidence class;
- actor and dependency references;
- event payload digest;
- previous_event_hash and event_hash.

A correction never edits a committed record. A new record must identify the superseded interpretation and preserve both versions.

The event chain provides tamper evidence under its stated hash assumptions; it does not prove the truth of event contents, signer independence, trusted time, or protection from a compromised writer.

SEGMENTATION-10 ledger events remain unchanged. SEGMENTATION-11 promotion records reference SEGMENTATION-10 event IDs and inquiry-manifest digests; they do not mutate the source ledger.

## 7. Partition and information-flow invariants

- Qualification, Train, Validation, Target, and Final Held-out partitions have disjoint item IDs, source artifacts, context-family IDs, and near-duplicate lineage according to the declared partition policy.
- Qualification workers receive only blind item payloads; no anchors, reference decisions, peer judgments, or target labels.
- Reference builders freeze anchor/provenance records and protocol digests before candidate answers are unblinded.
- Candidate answers do not enter reference construction or qualification-set selection.
- Evaluators receive private reference records only after collection closes and return aggregate metrics only.
- Target workers receive no qualification answers, anchors, or reference keys.
- Final Held-out remains inaccessible to every SEGMENTATION-11 component.
- Process separation is not an OS security boundary; trusted coordinator and host risks must be documented.

## 8. Minimum contract validation cases

Before implementation is considered valid, schema/semantic tests must reject:
1. EXTERNALLY_ANCHORED item without an AnchorRecord.
2. Anchor whose proposition scope does not entail the scored claim.
3. EXPERT_REVIEWED_NON_GOLD item containing a truth-bearing answer key.
4. AMBIGUOUS item with only one admissible alternative and no open-set rule.
5. UNKNOWN item with a forced expected label.
6. Reviewer independence inferred solely from different IDs or organizations.
7. Dependency graph with missing referenced nodes or silently dropped UNKNOWN edges.
8. Synthetic fixture result promoted to natural-language adjudicator qualification.
9. Panel concordance included in truth-based accuracy numerator.
10. Qualification and target partitions sharing a source/context family or near-duplicate lineage.
11. Threshold or metric changed after candidate answers are unblinded.
12. Insufficient sample precision reported as PASS.
13. A reference promotion that omits the source SEGMENTATION-10 event/manifest digest.
14. An amendment that overwrites an earlier judgment or ledger event.
15. Any SEGMENTATION-11 process attempting to access Final Held-out.

## 9. Open decisions before implementation

These are intentionally unresolved and must be settled with explicit rationale:
- canonical JSON serialization/canonicalization library and version;
- exact text/span coordinate convention (Unicode code points, UTF-8 byte offsets, or another single declared representation);
- whether raw text is embedded or referenced through content-addressed artifacts;
- access-control mechanism for evaluator-only reference records;
- dependency disclosure questionnaire and its limits;
- sampling frame and cluster design for the first anchored task;
- interval method and precision objective;
- exact protocol status transition vocabulary.

No default should be silently chosen in code. The next protocol review should resolve these decisions before creating runtime models.

## 10. Bounded conclusion

This contract makes evidence provenance, claim scope, dependency uncertainty, and qualification dimensions explicit enough to guide a later implementation. It does not create a trustworthy linguistic gold set, prove reviewer independence, establish statistically adequate sample sizes, or qualify any real adjudicator.

Status remains PROTOCOL DESIGN ONLY. No code, human data, CI PASS, calibration update, or Final Held-out access is claimed.
