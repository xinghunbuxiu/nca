# NCA Knowledge Base and Archive Standard

Status: design baseline for implementation. This document defines a knowledge-management contract; it does not claim that a production knowledge database, remote archive, or distributed retrieval service is deployed.

## 1. Purpose and boundary

NCA needs a durable knowledge base, not an ever-growing folder of training files. The knowledge base organizes material learned from sources, preserves provenance and revision history, distinguishes candidate knowledge from accepted knowledge, and makes archived knowledge retrievable across machines.

Keep three concerns distinct:

- **Knowledge base**: logical records and relationships used by cognition and retrieval.
- **Archive**: durable preservation of source material, learning events, evidence, decisions and historical versions.
- **Indexes/caches**: rebuildable projections that accelerate search. They are never the only copy or authority.

The experiment archive standard remains in force for research experiments. A knowledge record is not automatically an experiment, and an experiment result is not automatically accepted knowledge.

## 2. Knowledge lifecycle

Every item moves through explicit states; state changes are appended as events rather than silently overwriting prior content.

1. **RECEIVED** — material or candidate record arrived; provenance is incomplete until checked.
2. **INGESTED** — source bytes and metadata are archived or referenced by verified content digest.
3. **EXTRACTED** — candidate concepts, claims, relations or questions were proposed.
4. **UNDER_REVIEW** — evidence, scope, ambiguity, contradictions and duplicate candidates are being evaluated.
5. **ACCEPTED** — accepted for a stated scope and evidence basis; this is not a universal truth guarantee.
6. **DISPUTED** — credible conflicting evidence or unresolved adjudication exists.
7. **REJECTED** — candidate is not accepted for the stated reason; preserve it and its evidence.
8. **SUPERSEDED** — a later version or replacement is preferred; retain the earlier version and link both.
9. **RETRACTED** — withdrawn from active use under an explicit correction/retraction event; preserve history subject to privacy/legal deletion rules.

Do not collapse DISPUTED, REJECTED, RETRACTED and SUPERSEDED into a generic deleted flag. Retrieval defaults to current eligible records but can expose historical states when requested.

## 3. Logical archive collections

Use collections as logical namespaces, not mandatory physical databases:

- **sources** — original documents, captures, datasets and source metadata.
- **concepts** — concept identity, labels, definitions, aliases and scope.
- **claims** — propositions with subject, predicate, object/value, qualifiers and scope.
- **relations** — typed links between concepts/claims/sources; relation vocabulary is extensible and not hard-coded to a single domain.
- **evidence** — exact source references, quotations or byte ranges, observations, tests and provenance.
- **uncertainties** — ambiguity, missing evidence, confidence rationale and open questions.
- **learning-events** — append-only ingest, extraction, review, correction and evaluation events.
- **experiments** — links to the permanent experiment archive; do not duplicate or rewrite experiment results.
- **snapshots** — portable, verifiable point-in-time knowledge projections with their input event/head references.
- **model-artifacts** — optional embeddings, adapters, weights and checkpoints with format, version and reproducibility metadata.

## 4. Minimum portable record envelope

Every portable knowledge object must carry an envelope with:

- `schema`: stable schema identifier.
- `schema_version`: explicit version; unknown major versions fail closed.
- `record_id`: stable globally unique identifier, never reused.
- `record_type`: source, concept, claim, relation, evidence, uncertainty, learning_event, correction or snapshot.
- `created_at` and optional `observed_at`: informational timestamps, not trusted time proofs.
- `origin_node` and `producer`: declared origin and software identity/version; these are claims unless authenticated separately.
- `content_digest`: digest of the exact canonical record bytes under a declared byte profile.
- `provenance`: references to parent records, source digests, extraction method/version and relevant offsets.
- `access`: classification and permitted audiences.
- `retention`: retention class and deletion/expiry requirements.
- `lifecycle`: current projection state plus the event that produced it.

The byte profile must be specified and tested before signing or hashing records. Do not call it RFC 8785/JCS unless a conforming implementation and test vectors are added. A digest proves byte identity, not source authenticity or truth.

## 5. Record-specific minimum fields

### SourceMaterialRef
- source ID, media type, byte length, digest algorithm and content digest;
- origin URI or user-supplied provenance description, acquisition method and acquisition timestamp;
- language when known, title when available, access classification and retention policy;
- storage object reference, not an assumed local filesystem path.

Raw content is stored once as an immutable content-addressed object when retention is permitted. Derived records reference its digest and exact byte/character range where the extraction format supports stable offsets. Do not embed a full article into every claim.

### Concept
- concept ID, preferred label, language, aliases, definition candidate and domain/scope;
- supporting and contradicting evidence references;
- lifecycle state and links to prior/successor concept versions.

Concept labels and domain taxonomies are data, not hard-coded schema branches.

### Claim
- claim ID, normalized proposition representation, natural-language rendering, scope and qualifiers;
- evidence references, counter-evidence references, status, uncertainty and evaluation method;
- explicit distinction between source assertion, NCA inference and independently observed result.

A claim without supporting evidence may be retained as a hypothesis or question, but must not be promoted to ACCEPTED merely because a model generated it.

### Relation
- relation ID, subject/object record IDs, relation type, direction and scope;
- evidence and provenance references; lifecycle state.
- Relation types are extensible values. Validation checks structural integrity without baking domain facts into code.

### EvidenceRef
- evidence ID, source/object digest, locator (byte range, page/paragraph, timestamp or structured path), excerpt digest if applicable;
- evidence kind (source statement, direct observation, computation, test, human review, etc.);
- collector/producer and method version; independence is UNKNOWN unless separately established.

### Uncertainty
- uncertainty ID, target record, uncertainty kind, reason, missing information and resolution criteria;
- competing interpretations and evidence needed to discriminate them.
- Numeric confidence is optional and must include calibration/method metadata; never treat an uncalibrated model score as probability of truth.

### LearningEvent and Correction
- event ID, event type, actor/worker, input digests, output record IDs, method/model version, parameters and evaluation outcome;
- correction events identify the exact prior record/version, reason, replacement or retraction, supporting evidence and reviewer/authority.
- Events are append-only. Corrections amend the active projection; they do not erase the original record.

### KnowledgeSnapshot
- snapshot ID, authoritative Anchor revision/event head, included record IDs/digests, excluded states/filter policy, schema versions and index-build metadata;
- snapshot digest and optional signature; source objects remain separately addressable.
- A snapshot is a reproducible view, not a substitute for event history.

## 6. Archive tiers and storage placement

Use a storage policy based on size, access frequency, sensitivity and durability:

- **Hot metadata**: current record envelopes, heads and small active projections; served by the coordinator/transactional metadata service.
- **Immutable object archive**: original source bytes, attachments, large evidence and model artifacts; content-addressed object storage with retention and access controls.
- **Versioned review repository**: schemas, documentation, selected text knowledge bundles, experiment protocols and human-reviewed snapshots in GitHub/Gitee.
- **Rebuildable indexes**: full-text, vector and graph indexes; rebuild from archived records and event history.
- **Local worker cache**: bounded working set and explicitly pinned offline bundles; disposable and never authoritative.

GitHub/Gitee are not the sole archive for large/high-volume binaries and are not the live coordinator. Object storage is not automatically a transaction coordinator. The coordinator commits authoritative references and state transitions under its atomicity contract.

## 7. Classification, privacy and retention

Every source and derived record inherits or explicitly narrows the source access classification. At minimum support PUBLIC, INTERNAL, PRIVATE and RESTRICTED, with policy-defined audience and export rules.

- Do not mirror private user material into public GitHub/Gitee repositories.
- Encrypt restricted objects in transit and at rest; keep encryption keys outside the archive package.
- Record consent, purpose, retention deadline and deletion obligations where applicable.
- Deduplication must not cause one user's deletion request to be ignored because another record references identical bytes. Use per-tenant access references or equivalent lifecycle controls.
- Deletion must remove eligible content and replicas according to policy while preserving only legally permitted minimal tombstone/audit metadata. Immutability is not an excuse to retain personal content indefinitely.
- Replication scope is policy-driven; not every node receives every object.

## 8. Retrieval contract

Retrieval returns records with provenance, state and uncertainty—not just unqualified text.

A retrieval result should include:
- record ID/type/version and lifecycle state;
- relevance/ranking explanation or retrieval method version;
- supporting and contradicting evidence references;
- source digests and locators;
- scope, uncertainty and unresolved conflict indicators;
- snapshot/head revision from which the result was read.

Default retrieval excludes REJECTED and RETRACTED records from active answers, labels DISPUTED records clearly, and may include SUPERSEDED records only as history or when explicitly requested. Retrieval must never silently turn a source statement into an NCA-verified fact.

## 9. Deduplication, revision and conflict handling

- Source-object deduplication uses exact content digest and declared digest algorithm; provenance records remain distinct even when bytes match.
- Semantic similarity may suggest duplicate concepts/claims but cannot merge them automatically without a reviewable decision.
- Conflicting claims coexist with explicit scope, evidence and conflict links until resolved.
- A correction creates a new record/event and links to the prior version. No in-place historical rewrite.
- Multiple workers may submit candidates offline. The coordinator assigns authoritative event order and resolves stale-head conflicts; workers do not independently rewrite the trusted knowledge head.
- Preserve alternative interpretations where evidence does not decide between them.

## 10. Export, import and recovery

A portable knowledge export includes a manifest, schema versions, record envelopes, referenced object digests, event range/head, snapshot metadata and signatures where configured.

Import must validate:
- safe paths and no duplicate object paths or record IDs;
- supported schema versions and exact required/allowed fields;
- byte lengths and content digests for every object;
- all referenced objects exist or are explicitly declared external/unavailable;
- provenance references are structurally valid and do not create forbidden cycles;
- event sequence/parent continuity and snapshot-to-head binding;
- access and retention policy before copying or exposing data;
- independently provisioned trust pins and a fresh authoritative head check.

Import is not allowed to make an older or forked snapshot authoritative merely because its internal timestamp is newer. Missing objects, digest mismatch, unsupported major schema, duplicate IDs or stale/forked head must fail closed or enter an explicit quarantine workflow.

## 11. Indexing and growth control

Indexes are derived, versioned and rebuildable. Store the index engine/version, tokenizer/embedding model version, configuration, source head and build digest. An index result is not evidence that the underlying claim is true.

Control growth with:
- immutable object deduplication;
- tiered retention and archival;
- per-worker cache quotas, LRU/age eviction and explicit pinning;
- index compaction/rebuild and stale-index detection;
- selective replication and lazy fetch;
- separate quotas for raw sources, derived artifacts, logs and model artifacts.

Do not delete the only authoritative source object as a cache-eviction action.

## 12. First implementation milestones

1. Define strict versioned schemas for the common envelope and the eight core record types.
2. Implement validators for exact fields, references, lifecycle states, access/retention metadata and digest syntax.
3. Implement content-addressed object write/read plus portable manifest generation and verification.
4. Implement append-only learning-event records and a deterministic knowledge snapshot projection.
5. Add adversarial tests: duplicate IDs, missing references, digest mismatch, unsupported schema, tampered event order, stale snapshot, private-data export denial and correction-history preservation.
6. Add retrieval over the validated snapshot with provenance and uncertainty in every result.
7. Integrate a learning loop only after archive and retrieval semantics are testable.

Use temporary directories only as disposable test fixtures. Do not create a local SQLite authority. No production cloud database, archive service, vector database or cross-machine synchronization is claimed until implemented and verified.

## 13. Acceptance principle

A knowledge base is acceptable only when NCA can answer: **what does it currently believe, why does it believe it, where did the evidence come from, what is uncertain or contradictory, what changed, and can another machine reconstruct the same view from the archive?**


## 14. Record digest scope clarification

To avoid a self-referential digest, `content_digest` is SHA-256 over the declared canonical UTF-8 serialization of the record with the `content_digest` property omitted. A signature, if present, covers a separately specified complete byte sequence. The schema file is a structural contract only: it does not implement canonicalization, digest calculation, signature verification, cross-record referential integrity, or transaction semantics. These require executable validators and conformance tests.


## 15. Reference canonical byte profile (implementation baseline)

The current Python reference implementation uses the provisional profile identifier `NCA-CJSON-1`:

- Input is one JSON object; serialize with object keys sorted lexicographically by Unicode code point.
- UTF-8 output; preserve Unicode characters directly (do not ASCII-escape them).
- Use compact separators with no optional whitespace: comma `,` and colon `:`.
- Reject NaN and positive/negative infinity; preserve input Unicode code points without normalization.
- For `content_digest`, omit that property before serialization, then compute lowercase SHA-256 and prefix it with `sha256:`.
- The complete record, including `content_digest`, is serialized separately when a future signature profile is defined.

This is a deterministic Python reference profile with a pinned fixture digest, **not yet a cross-language canonicalization standard**. Floating-point number formatting and cross-runtime equivalence still require explicit conformance vectors and review. Do not use this profile for cross-language signatures, trust decisions or irreversible distributed identifiers until those tests exist. The current digest detects accidental or deliberate byte-level changes only when the expected digest is trusted; it does not authenticate the source or prove truth.


## 16. First local archive adapter implementation

The repository now includes `nca/knowledge_archive.py` as a local reference adapter:

- Raw objects are stored under content-addressed SHA-256 paths and verified on every read.
- Knowledge records are validated, serialized and stored as immutable record blobs.
- Deterministic ZIP export uses ZIP_STORED, a fixed member timestamp, sorted member order and a canonical manifest.
- Verification rejects duplicate ZIP members, path traversal, symlink members, unexpected compression, missing/unexpected members, record/object digest mismatch, duplicate record IDs, source-object omission and source byte-length mismatch.
- Restore verifies the complete package before writing immutable objects and records into a new local archive root.
- Plaintext export is denied for PRIVATE and RESTRICTED records. An encrypted private-export format is not implemented.

This adapter is intentionally not the production storage layer. It has no cross-process transaction coordinator, no distributed CAS, no remote sync, no encryption-at-rest, no retention/deletion orchestration and no multi-tenant authorization. Its filesystem root is a local reference/test adapter only. Do not treat successful ZIP verification as authenticity: the manifest is not signed and an attacker able to replace both data and manifest can recompute hashes. A future signed export must use independently provisioned trust pins and a separately reviewed signature profile.

### Archive adapter CI evidence

On exact commit `1b97fb296a69ecb6bd5bb336dfd5fbea92540a51`, Push Run #47744614441 / workflow run #340:
- knowledge record tests: 20 passed;
- Draft 2020-12 schema tests: 6 passed;
- archive export/recovery tests: 11 passed;
- Node reference job: passed;
- the full Python job still failed only at the separate SEG-11 external monotonic anchor test `test_concurrent_revocation_and_release_have_one_linearized_order`, which raised `AttributeError: FakeAnchorService has no attribute decision_log`.

The archive suite's 11 passing tests cover deduplication, object/record tampering, deterministic export, missing source objects, duplicate ZIP members, path traversal, cross-root restore, private plaintext-export denial and source byte-length mismatch.


### Archive export hardening amendment

The archive adapter now requires the exported object set to equal the set of source objects referenced by the exported source records. This prevents an unreferenced object from being smuggled into an otherwise valid package, including an object that may belong to a private source whose record was omitted. Verification independently enforces the same relationship and checks source byte length against the archived object.

The additional orphan-object regression test passes. Exact commit `387941657efb3f1d2a23b9c3a588c6eeaf4f6cdf`, Push Run #47744995430 / workflow #344: archive tests 12/12, record tests 20/20 and schema tests 6/6 passed. The full workflow remains red only at the same separate SEG-11 `FakeAnchorService.decision_log` test failure.


### Closed archive reference validation amendment

The archive builder and verifier now validate the complete selected record set before accepting an export:

- record IDs must be unique;
- every declared record reference must resolve within the same archive;
- referenced record type and optional pinned content digest must match;
- typed fields such as evidence-to-source and claim-to-evidence must target the permitted record kind;
- provenance parent relationships must form an acyclic graph.

The current portable archive is therefore a **closed record set**. External references are not silently accepted; a future format revision must declare them explicitly in the manifest. This validator does not yet enforce event sequence continuity, learning-event append-only head semantics or lifecycle transition authorization.

Exact commit `c5acb21301c996e97915889d07505d18ddcedd59`, Push Run #47745377883: archive tests passed 17/17, knowledge record tests 20/20 and schema tests 6/6. Node reference job passed. Full workflow remains red at the separate SEG-11 external monotonic anchor test.
