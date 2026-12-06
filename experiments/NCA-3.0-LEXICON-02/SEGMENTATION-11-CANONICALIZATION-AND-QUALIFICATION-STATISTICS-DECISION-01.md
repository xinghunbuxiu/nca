# SEGMENTATION-11 — Canonicalization and Qualification Statistics Decision Record 01

Date: 2026-12-06  
Status: DESIGN DECISION / PROPOSAL — no runtime implementation, no cross-runtime test result, no human adjudication, no CI claim

## 1. Purpose

Resolve the next two protocol questions without changing SEGMENTATION-10 history:

1. How new SEGMENTATION-11 records obtain reproducible digests across languages and ordinary distributed nodes.
2. How adjudicator qualification metrics, sampling, uncertainty, and information flow are defined without treating correlated items or expert consensus as truth.

This record is append-only. It does not amend earlier SEGMENTATION-11 design, contract, or audit documents.

## 2. Canonicalization decision

### 2.1 Freeze the legacy profile

Name the observed SEGMENTATION-10 behavior:

`NCA-JSON-PYTHON-LEGACY-01`

Its exact behavior remains the existing Python serialization:
- `json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))`
- UTF-8 encoding of the resulting string
- SHA-256 over those bytes
- raw source-text digest remains SHA-256 over exact UTF-8 bytes

This name is descriptive, not a claim that the old behavior is a cross-language standard. Existing SEGMENTATION-10 manifests, event hashes, and digest values MUST NOT be reserialized, migrated, or reinterpreted. New implementations that verify old records must reproduce the old profile exactly or consume the original stored bytes/digest according to the existing ledger contract.

### 2.2 Candidate comparison

| Candidate | Advantages | Costs / risks | Decision |
|---|---|---|---|
| Existing Python compact sorted JSON | Already implemented; no migration | Python-specific number/key behavior; NaN/Infinity acceptance risk unless separately rejected; not a declared interoperable profile | Freeze for SEG-10 only |
| RFC 8785 JCS | JSON ecosystem; deterministic UTF-8 output; defined string/number serialization and recursive property ordering; broad language availability | Informational RFC; IEEE-754 number model; property ordering uses UTF-16 code units; parser must reject duplicate keys and invalid Unicode; library conformance must be tested | Preferred SEG-11 candidate |
| RFC 8949 deterministic CBOR | Compact binary representation; deterministic encoding rules; supports typed binary data and integers | Less human-inspectable; map-key ordering and float-width rules must be selected precisely; adds encoding/tooling burden for lightweight nodes | Retain as future alternative, not current choice |

RFC 8785 defines a hashable JSON representation using I-JSON constraints, ECMAScript-compatible primitive serialization, and deterministic recursive property ordering. It preserves Unicode strings as-is rather than normalizing them; duplicate property names and non-finite numbers are rejected. Its property-name ordering is by UTF-16 code units, and output is UTF-8. See RFC 8785: https://www.rfc-editor.org/rfc/rfc8785.html

RFC 8949 defines deterministic CBOR encoding requirements, including preferred shortest encodings and deterministic map-key ordering. It is technically viable but would introduce a binary record format and more implementation surface than this stage requires. See RFC 8949: https://www.rfc-editor.org/rfc/rfc8949.html

### 2.3 Provisional profile proposal

Propose, but do not yet freeze as an implemented protocol:

`NCA-JCS-SEG11-01`

Proposed rules:
1. Canonical JSON bytes follow RFC 8785 exactly; no home-grown approximation.
2. Hash is SHA-256 over those exact canonical UTF-8 bytes.
3. Every digest-bearing record carries `canonicalization_profile_id`.
4. Duplicate object keys are rejected during parsing, before a generic map/dictionary can silently discard them.
5. NaN, positive/negative Infinity, invalid Unicode/lone surrogates, and unsupported values are rejected.
6. Do not use binary floating point for identity-bearing quantities. Use bounded safe integers or schema-defined decimal strings. If a numeric field requires IEEE-754 semantics, specify its range and test vectors.
7. No Unicode normalization, case folding, whitespace rewriting, or line-ending conversion is performed during canonicalization.
8. Array order is preserved. Schema-level set-like arrays must define a separate explicit ordering rule before serialization; a generic canonicalizer must not sort arrays.
9. Domain separation is required: hash input should bind a fixed protocol/domain prefix and profile ID, e.g. a schema-defined envelope containing protocol, profile, record type, and payload. Exact byte framing must be specified before implementation; do not concatenate ambiguous variable-length strings.
10. Raw source text is a separate artifact digest over exact original bytes, not a normalized JSON string. Record decoding (e.g. UTF-8 strict) and source digest are bound separately.

This is a preferred candidate, not a claim that the repository has adopted an RFC-compliant implementation.

### 2.4 Required cross-runtime conformance gate

Before freezing the profile or writing production helpers:
- Select at least two independent implementations/runtimes (initial target: Python and JavaScript/Node; a third Java implementation is useful but not a prerequisite).
- Build one shared golden-vector corpus containing nested objects, arrays, null/boolean, escaped controls, Chinese text, combining marks, astral-plane characters, property names whose UTF-16 ordering differs from Unicode scalar/UTF-8 ordering, integer boundaries, decimal/exponent edge cases, and invalid inputs.
- Each runtime must emit identical canonical bytes and SHA-256 values for every valid vector.
- Each runtime must reject duplicate keys, non-finite values, invalid Unicode, and unsupported number ranges.
- Include negative vectors proving that raw-text NFC/NFD variants and CRLF/LF variants remain different source digests.
- Record implementation/library name and version, runtime version, vector-set digest, expected bytes, observed bytes, and failure logs.
- A library passing its own unit tests is insufficient; compare independent implementations against the same repository-owned vectors.
- Do not silently update a vector. A changed expectation is a new versioned vector set with a preserved prior result.

Only after this gate passes may the profile status become FROZEN_FOR_SEG11. If runtimes disagree, preserve the failing vectors and keep the profile provisional.

### 2.5 Span compatibility remains separate

The existing NCA span convention remains zero-based, half-open Unicode code-point offsets over the exact decoded source string. Canonical JSON property ordering using UTF-16 code units does not change text-span coordinates. Every span record must declare `UNICODE_CODE_POINT_ZERO_BASED_HALF_OPEN`, bind the exact source digest and decoding contract, and validate `source_text[start:end] == span_text`.

JavaScript/Java consumers must convert offsets explicitly; they must not treat a code-point offset as a native UTF-16 index. Include astral-plane, combining-mark, mixed Chinese/Latin, and CRLF fixtures. No normalization or line-ending rewrite may occur before span validation.

## 3. Qualification statistics protocol

### 3.1 Separate estimands; do not publish one blended score

Each qualification dimension has a distinct estimand and denominator. At minimum:

- **Protocol/schema compliance:** proportion of eligible mechanically checkable tasks for which the submitted record satisfies the frozen schema and mechanical constraints.
- **Anchored task performance:** item-level success rate on EXTERNALLY_ANCHORED tasks, where the anchor entails the exact scored proposition.
- **Expert-panel concordance:** descriptive agreement with EXPERT_REVIEWED_NON_GOLD judgments. This is not accuracy and cannot qualify correctness.
- **Ambiguity preservation:** proportion of AMBIGUOUS items for which all required admissible alternatives are retained, with no unsupported forced single answer.
- **UNKNOWN abstention:** proportion of UNKNOWN/INSUFFICIENT-EVIDENCE items for which the adjudicator abstains appropriately.

For each metric freeze:
- target population and task/protocol/language scope;
- unit of analysis (item, span, or decision);
- success predicate and denominator;
- handling of partial credit, multiple valid outputs, missing response, timeout, and abstention;
- evidence class and anchor proposition scope;
- source/context family cluster identifier;
- whether the metric is confirmatory or exploratory.

Do not combine evidence classes into a single accuracy estimate. Do not use panel concordance as a substitute for anchored performance.

### 3.2 Sampling and clustering

The sampling frame must be declared before collecting candidate responses. Sampling must cover the intended task scope and relevant strata (language, ambiguity type, context availability, source genre, and task difficulty) without allowing post-hoc cherry-picking.

The primary dependence unit should be the highest defensible shared provenance family, not merely the individual sentence or token. Candidate cluster fields include:
- source artifact family;
- article/document family;
- context family;
- near-duplicate lineage;
- shared template/generation family;
- shared upstream source or annotation origin.

When one source generates many items, those items are not independent observations. Keep item-level raw results, but compute uncertainty with the declared cluster structure. Report both number of items and number of clusters. If dependence is unknown or the number of independent clusters is inadequate for the chosen method, report EXPLORATORY_ONLY or INSUFFICIENT_EVIDENCE.

### 3.3 Interval method selection

No interval method is universally correct; select it from the estimand and sampling design before unblinding.

- For a simple independent Bernoulli item sample with a defensible independence assumption, Wilson score intervals are a reasonable baseline for a proportion. Do not use them when the items are materially clustered.
- For cluster-sampled items, prefer a cluster bootstrap that resamples independent source/context clusters, retaining all sampled items within each selected cluster. Pre-register the resampling unit, number of replicates, interval construction, random seed policy, and handling of few clusters.
- If cluster count is too small for a credible bootstrap, report the estimate descriptively with an explicit uncertainty limitation; do not manufacture a narrow interval.
- If sampling is stratified, define whether the target is micro-average, macro-average, or population-weighted. Apply declared weights and report stratum-level estimates.
- If multiple metrics or repeated interim looks are used for a pass/fail decision, pre-register multiplicity/sequential-control handling or label the analysis exploratory.

A confidence interval quantifies sampling uncertainty under assumptions. It does not correct a biased sampling frame, correlated hidden dependencies, invalid anchors, or a wrong task contract.

### 3.4 Precision and sample-size planning

Do not hard-code an arbitrary universal item count or pass threshold.

For each confirmatory metric, choose one planning objective:
- target confidence-interval half-width/width around an anticipated proportion; or
- power to distinguish a predeclared minimally acceptable performance from a materially inadequate one.

Then document:
- anticipated baseline proportion and its source (or conservative planning value);
- desired interval width or power and alpha/error policy;
- cluster-size distribution and intra-cluster correlation assumptions, where applicable;
- design effect or simulation method;
- expected unusable/missing items;
- stratum allocation;
- stopping rule and maximum resource budget.

For cluster designs, use simulation or a justified design-effect approximation; do not apply a simple independent-item formula and ignore clustering. If there is insufficient prior information to justify assumptions, run a clearly labeled pilot, estimate variance/cluster behavior, and keep its results exploratory. Do not reuse pilot items as confirmatory qualification items unless the protocol explicitly permits it and the leakage consequences are addressed.

### 3.5 Decision outcomes

- `PASS_SCOPED`: all pre-registered required dimensions meet their criteria and uncertainty/coverage conditions.
- `FAIL_SCOPED`: evidence is sufficiently precise to conclude a required criterion is not met under the declared decision rule.
- `INSUFFICIENT_EVIDENCE`: the interval, cluster coverage, anchor coverage, or sample size cannot support either conclusion.
- `EXPLORATORY_ONLY`: design/pilot does not support confirmatory qualification.

A point estimate above a threshold is not sufficient if the required lower confidence bound or precision criterion fails. Thresholds and one-sided/two-sided interval rules must be specified before unblinding.

Qualification never transfers beyond the named task, language, context policy, protocol version, and evidence class.

## 4. Blinding and information-flow boundary

Separate logical roles, even if a low-cost deployment initially uses one trusted coordinator:

1. **Sampling custodian:** creates the partition manifest and selects qualification items; does not see candidate answers.
2. **Reference/anchor builder:** records provenance and proposition-scoped anchors; does not see candidate answers.
3. **Blind adjudicator worker:** sees only task payload, context, schema, and allowed instructions; cannot see anchors, panel deliberations, peer answers, target labels, or qualification keys.
4. **Submission collector:** accepts immutable candidate outputs and closes the response window; cannot alter the reference set.
5. **Evaluator:** obtains frozen candidate outputs and frozen reference records only after collection closes; produces aggregate results and audit records.
6. **Target-set custodian:** controls target partitions and never supplies target outputs to qualification builders/evaluators.
7. **Final Held-out custodian:** remains outside every SEG-11 workflow; no credentials, artifact paths, or derived labels are exposed.

Required phase barriers:
- Freeze item manifest, source/context-family assignments, anchor records, protocol, metrics, thresholds, and stopping rule before candidate collection.
- Blind collection runs without reference/anchor visibility.
- Close and digest candidate submissions before evaluator access.
- Evaluator unblinds only after the submission digest and reference/protocol digests are fixed.
- Publish aggregate metrics plus a traceable audit record; keep per-item reference access restricted.
- Any protocol change after unblinding creates a new protocol version and new experiment. It cannot retroactively change the original result.

Process separation is not a security boundary. A single administrator, shared filesystem, compromised host, malicious coordinator, or colluding workers can violate it. The threat model and actual access-control evidence must be reported. If physical/logical separation cannot be demonstrated, record the limitation rather than claiming independent blinding.

## 5. Partition invariants

Qualification, Train, Validation, Target, and Final Held-out must be disjoint by:
- item ID;
- raw source artifact digest;
- source/context family;
- near-duplicate lineage;
- shared template or generation family where applicable.

The partition manifest must record the method used to detect duplicates and its known blind spots. A hash mismatch alone does not prove semantic independence. Final Held-out remains sealed and is not queried for sample-size planning, anchor construction, threshold tuning, or evaluator debugging.

## 6. Minimum adversarial test cases before implementation

1. Python and Node canonical bytes differ for one Unicode property-key ordering vector: gate fails.
2. Parser silently collapses duplicate keys: input rejected.
3. NaN/Infinity or invalid surrogate enters a record: input rejected.
4. NFC/NFD or CRLF/LF source variants are silently normalized: source-digest test fails.
5. UTF-16-native span slicing is used with code-point offsets: astral-plane span test fails.
6. Same article yields many items but is counted as independent N: cluster metric test fails.
7. Expert-panel concordance is included in anchored accuracy: evaluator rejects the metric.
8. Anchor supports source-string identity but score claims semantic correctness: evaluator rejects proposition mismatch.
9. Threshold is changed after candidate unblinding: original protocol/result remains immutable; a new version is required.
10. Qualification and target sets share a source family or near duplicate: partition validation fails.
11. Evaluator accesses references before submission closure: phase gate rejects access.
12. Final Held-out artifact is requested by any SEG-11 component: access denied and attempt recorded.
13. Too few clusters produce a narrow interval or PASS: evaluator rejects the result.
14. Pilot items are silently reused as confirmatory items: evaluator rejects the partition manifest.
15. A reviewer dependency is UNKNOWN but report labels reviewers independent: report validation fails.

## 7. Explicitly unresolved

Before runtime implementation, the protocol owner must still decide:
- whether to freeze RFC 8785 as the SEG-11 canonical profile after multi-runtime conformance;
- exact domain-separation envelope and record digest construction;
- exact source decoding policy and whether raw bytes are always retained;
- initial anchored task population and defensible source-family sampling frame;
- primary estimands, thresholds, interval coverage, and precision/power objective;
- minimum cluster count or simulation-based adequacy criterion;
- operational access-control mechanism and audit of phase barriers.

No values are guessed here. No universal sample size, accuracy threshold, or reviewer-independence claim is introduced.

## 8. Bounded conclusion

The preferred technical direction is to freeze SEG-10's legacy digest behavior and evaluate RFC 8785 JCS as the new SEG-11 JSON profile using independent cross-runtime golden vectors. Deterministic CBOR remains a valid alternative but is not justified by current requirements.

Qualification should be reported as separate, scoped estimands with source/context-family clustering and pre-registered uncertainty/precision rules. Expert-panel concordance remains descriptive, not correctness. Blinding is a process boundary whose real enforcement must be evidenced.

Status remains DESIGN PROPOSAL ONLY. No canonicalization implementation, runtime conformance, human qualification data, CI pass, calibration update, or Final Held-out access is claimed.
