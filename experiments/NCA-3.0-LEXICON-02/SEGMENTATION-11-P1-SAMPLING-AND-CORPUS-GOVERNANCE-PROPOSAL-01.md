# SEGMENTATION-11 — P1 Sampling and Corpus Governance Proposal 01

Date: 2026-12-06  
Status: PROPOSAL ONLY — not frozen; no corpus acquired; no human evaluation data

## 1. Purpose

Specify a reproducible, low-bias acquisition and sampling procedure for the P1 natural-text source-alignment pilot. P1 scores only whether a system can locate a supplied excerpt in an exact source artifact and report the required occurrence classification and offsets. It does not score linguistic segmentation correctness.

This proposal operationalizes the open decisions in the Anchored Task Taxonomy and Pilot Design. It does not authorize corpus acquisition, publication, or candidate evaluation.

## 2. Recommended initial scope (provisional)

### Languages

Start with Simplified Chinese and English, analyzed as separate strata. Do not pool language-specific rates into a single headline score. This is a bounded first scope aligned with the project's existing Chinese/English learning fixtures, not a claim that the two languages are representative of language generally.

Do not silently include Traditional Chinese, code, markup, OCR output, mixed-script language identification tasks, or additional languages. Such material may be retained as separately labeled stress cases only after the protocol explicitly admits it.

### Genres

For the first exploratory pilot, use short-form informational prose and public-domain literary prose as separate genre strata. Exclude user-private material, personal correspondence, medical/legal records, paywalled text, scraped social feeds, and material whose redistribution or retention rights are unclear.

A source's genre is descriptive metadata, not evidence that it is linguistically representative.

### Corpus size

Do not set a universal item count in this proposal. First conduct a small acquisition feasibility dry-run that records candidate source-family counts, license/permission status, duplicate rates, excerpt-generation yield, and operational cost. The dry-run is not a model evaluation and must not be reported as a performance result.

The exploratory pilot size and stopping rule must be selected only after that dry-run and recorded in a versioned protocol amendment. A confirmatory study requires a new frozen sample and a justified precision/power plan.

## 3. Source eligibility and rights

Every source artifact must have:
- stable source artifact ID;
- source title or descriptive label;
- creator/publisher where known;
- canonical origin URL or repository revision;
- acquisition timestamp;
- exact raw-byte SHA-256;
- declared encoding and decoding error policy;
- license or permission evidence, including version/URL where available;
- permitted uses (access, processing, storage, redistribution, publication of excerpts);
- retention/deletion constraints;
- source-family ID and provenance status.

Eligibility classes:
- PUBLIC_DOMAIN_CONFIRMED;
- OPEN_LICENSE_CONFIRMED;
- EXPLICIT_PERMISSION;
- RIGHTS_UNCLEAR (exclude from pilot);
- RESTRICTED_OR_PRIVATE (exclude).

A public URL is not itself a license. A source can be processed for internal evaluation without assuming the right to redistribute its full text. The corpus manifest should store provenance and rights evidence; the actual source bytes should be access-controlled according to the license and retention terms.

If the license permits only limited quotation, publish only metadata, digests, and minimal permitted excerpts. Reproducibility must not override rights restrictions. If exact source bytes cannot lawfully be retained, do not include that source in a reproducibility claim requiring byte-level re-verification.

## 4. Sampling units and clustering

Use a three-level hierarchy:

1. Source artifact: one exact byte sequence, identified by raw SHA-256.
2. Source family: documents that are the same work, edition lineage, syndicated copy, translation lineage, or near-duplicate family where provenance or similarity evidence supports grouping.
3. Item: one excerpt-alignment task derived from one source artifact.

The primary dependence/coverage unit is source family, not item. Report both item count and distinct source-family count. Multiple excerpts from one artifact or family increase item coverage but do not create additional independent source families.

Family assignment states:
- CONFIRMED_SAME_FAMILY;
- PROBABLE_SAME_FAMILY;
- DISTINCT_WITH_EVIDENCE;
- UNKNOWN_LINEAGE.

Conservative rule: confirmed and probable family members are clustered together. UNKNOWN_LINEAGE is not automatically treated as independent; report it separately and run sensitivity summaries with unknown-lineage items excluded. Do not infer independence from different URLs, filenames, publishers, or repository paths alone.

Exact duplicate detection uses raw-byte SHA-256. Near-duplicate detection may use a documented fingerprinting procedure, but it must not normalize or rewrite the source bytes used for offsets. Store algorithm/version, parameters, and similarity evidence. Similarity is a family-discovery signal, not proof of common authorship or independence.

Translations are not byte duplicates, but should be linked by translation-family metadata when known. Report language-specific strata and preserve the linkage for cluster-aware analysis where the study design requires it.

## 5. Text decoding and offset integrity

The immutable source artifact is the exact byte sequence. The task text is produced by a declared, deterministic decoding procedure recorded per source.

For the initial pilot:
- require strict UTF-8 decoding;
- reject invalid UTF-8 rather than silently replacing bytes;
- preserve decoded Unicode scalar sequence exactly;
- do not apply NFC/NFD normalization;
- do not normalize CRLF/LF;
- do not trim leading/trailing whitespace;
- do not rewrite tabs, spaces, punctuation, or markup;
- record the exact decoded-text digest separately from the raw-byte digest.

Offsets are zero-based, half-open Unicode code-point offsets over the exact decoded source string. They are not UTF-8 byte offsets or UTF-16 code-unit offsets. Every returned span must satisfy source_text[start:end] == excerpt_text exactly.

A source containing a lone surrogate cannot arise from strict UTF-8 decoding; malformed encoded input is rejected at acquisition/decoding, not repaired during evaluation.

## 6. Excerpt and task generation

Generate tasks only after source eligibility, source-family assignment, and source digests are frozen.

Each item should be generated by a deterministic, versioned procedure and record:
- item ID and generation procedure/version;
- source artifact ID, raw digest, decoded-text digest;
- source-family ID and family-assignment state;
- exact excerpt text and excerpt digest;
- expected occurrence class;
- all exact occurrence offsets for the declared matching rule;
- context payload/digest and context policy;
- Unicode stress class;
- excerpt length band and measured code-point length;
- item inclusion/exclusion reason, if applicable.

Occurrence classes:
- UNIQUE: exactly one exact occurrence in the decoded source;
- REPEATED: two or more exact occurrences;
- ABSENT: no exact occurrence.

For UNIQUE and REPEATED, the anchor is the exhaustive list of exact code-point offsets under the frozen matching procedure. For ABSENT, the anchor is a deterministic no-match result against the complete frozen decoded source. Do not use fuzzy matching, tokenization, normalization, case folding, punctuation removal, or whitespace collapsing in P1.

Avoid accidental leakage:
- Do not expose expected offsets, occurrence class, item-generation seed, or answer manifest to the candidate.
- Do not use item IDs that encode the answer or stratum.
- Do not include the excerpt in a way that accidentally reveals its location (e.g., surrounding source offsets or answer-bearing filenames).
- Candidate receives only the declared task contract and the permitted source/context payload.

## 7. Context policy

P1 is source alignment, not interpretation. Therefore context must be controlled, not improvised.

Recommended initial policy:
- provide the complete source artifact for the source-alignment task where artifact length is operationally manageable;
- if the full source is too large, define a deterministic, pre-generated context window and explicitly classify the item as CONTEXT_WINDOWED;
- never let the candidate choose a different source revision or fetch an updated live URL;
- keep excerpt text and source payload exactly fixed across candidates;
- record whether the candidate sees the entire source, a fixed window, or no surrounding context.

Do not mix full-source and windowed items without separate strata. A no-match claim is only valid against the complete declared search domain. If only a window is supplied, the result must be WINDOW_NO_MATCH, not SOURCE_ABSENT.

A later protocol may define sentence/paragraph context for P2 linguistic judgment. That is a different task and must not be silently imported into P1.

## 8. Stratification and selection

Before candidate evaluation, publish internally and freeze:
- eligible language × genre strata;
- Unicode stress categories (ASCII, CJK, combining marks, astral-plane characters, mixed);
- occurrence classes (unique, repeated, absent);
- excerpt length bands;
- full-source vs context-windowed status;
- source-family counts and known lineage limitations.

Selection should avoid allowing one large source family to dominate the item set. Use a documented family-first selection procedure, then a bounded number of excerpts per selected family. The cap and selection seed are open decisions to be set after the dry-run; they must not be tuned after seeing candidate results.

Report inclusion probabilities or the exact deterministic selection procedure. If selection is convenience-based, state that explicitly and do not claim population representativeness.

## 9. Blinding, custody, and audit

Separate roles where operationally feasible:
- corpus custodian: acquires sources, verifies rights, assigns family IDs, freezes manifests;
- item generator: generates excerpts and anchors from the frozen corpus;
- candidate operator: submits candidate inputs/outputs without access to expected labels;
- evaluator: verifies outputs only after submissions are closed and digested.

If one person performs multiple roles, disclose that limitation; role labels do not establish independence.

Freeze and hash:
- source manifest;
- rights/provenance manifest;
- family-link manifest;
- item manifest and answer/anchor manifest;
- generation code/version and configuration;
- candidate task payload manifest;
- evaluator version and configuration.

Candidate outputs are immutable submissions. Re-runs or corrections create new submission IDs; never overwrite an earlier output. Record time source and its trust limitations. Hashes provide integrity checks under stated assumptions; they do not prove acquisition truth, lawful rights, trusted time, or custodian independence.

## 10. Reporting

Report at minimum:
- item count and source-artifact count;
- distinct confirmed/probable family count;
- unknown-lineage count and sensitivity treatment;
- language and genre strata;
- occurrence-class distribution;
- Unicode-stress distribution;
- excerpt-length distribution;
- full-source/windowed distribution;
- rights eligibility classes;
- exact-offset success and occurrence-classification results by stratum;
- missing, malformed, timeout, and abstention counts;
- cluster-aware uncertainty method, if justified;
- limitations and any deviations from the frozen protocol.

Do not report a single pooled score if language, source-family dependence, task mode, or evidence class makes it misleading. Do not translate source-alignment results into lexical segmentation, semantic understanding, or general language competence.

## 11. Open decisions requiring protocol amendment

The following remain OPEN:
1. Confirm language scope: proposed Simplified Chinese + English.
2. Approve genre strata and source acquisition routes.
3. Select acceptable licenses and retention/deletion handling.
4. Define source-family similarity procedure and manual review policy.
5. Set maximum excerpts per family and selection seed policy.
6. Define maximum full-source size and deterministic window fallback.
7. Set exploratory pilot budget and stopping rule after acquisition dry-run.
8. Define custodian/evaluator separation and access-control implementation.
9. Define the later confirmatory estimand, precision/power objective, and cluster-aware interval method.

No defaults in this proposal become frozen merely by being written here. Approval must be recorded in a new protocol version, with this proposal retained unchanged.

## 12. Boundaries

- No source corpus was acquired by this document.
- No source license was verified and no rights conclusion is claimed.
- No candidate or human reviewer data was collected.
- No sample size, performance threshold, or qualification status was assigned.
- No SEG-10 ledger event was modified.
- No SEG-06 calibration/posterior was updated.
- Final Held-out remains sealed.
- P1 remains a source-alignment task; it does not validate linguistic segmentation correctness.
