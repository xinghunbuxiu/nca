# NCA Layered Architecture Implementation Status

- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
- Updated: 2026-12-07
- Architecture baseline: ADR-0001 Layered Cognitive Computing Architecture

## Completed in this architecture increment

- [x] Adopted layered architecture: Brain, Capability, Execution, Worker, Coordinator, Knowledge Store, and Workflow.
- [x] Defined placement policy: in-process first; batch where useful; local/remote Worker only when measured benefits or isolation justify it.
- [x] Defined performance measurement dimensions and baseline matrix.
- [x] Added Capability Manifest JSON Schema Draft 2020-12 v0.1.
- [x] Added dependency-free Python Capability manifest validator.
- [x] Added strict JSON duplicate-key and non-finite-number rejection for manifest ingestion.
- [x] Added focused Capability contract tests, including JSON Schema parity checks.
- [x] Added CI steps for learning-event ledger, Capability contract, and Execution Trace tests plus their JSON Schema checks.
- [x] Documented Capability v0.1 semantics and explicit non-goals.
- [x] Added Execution Envelope JSON Schema Draft 2020-12 v0.1.
- [x] Added dependency-free Execution Envelope validator, strict JSON ingestion, lifecycle invariants, and focused tests.
- [x] Documented Execution Trace v0.1 semantics and explicit non-goals.
- [x] Added thread-safe in-memory Capability Registry with immutable version registration and explicit lifecycle.
- [x] Added Capability Registry lifecycle, duplicate-version, detached-read, and concurrency tests.
- [x] Added version-pinned Capability dependency DAG validation and deterministic topological ordering.
- [x] Added optional exact-version ACTIVE registry check during DAG compilation.
- [x] Added deterministic topological ordering and cycle/unknown-dependency validation tests.
- [x] Added DAG tests to the CI workflow.
- [x] Documented Capability Registry and dependency graph performance/limitations.

## Latest Brain state controller increment (2026-12-07)

- Added `nca/brain_state.py`, `tests/test_brain_state.py`, and `docs/architecture/NCA_BRAIN_STATE_CONTROLLER_V0_1.md`.
- Added Brain state controller tests to CI. Commit `9af6384` triggers validation; result pending.
- This is a deterministic control-flow skeleton. It does not generate hypotheses, assess evidence, or autonomously learn. The optional event sink uses the existing append interface; distributed session CAS and durable recovery remain future work.

## Latest workflow executor increment (2026-12-07)

- Added `nca/in_process_workflow.py`, `tests/test_in_process_workflow.py`, and `docs/architecture/NCA_IN_PROCESS_WORKFLOW_V0_1.md`.
- Added the workflow executor test command to CI. Run #407 (ID `47804691388`) confirms the Workflow Executor test step passed. Node reference passed. The Python job still fails only at the separate SEG-11 external monotonic anchor test because its `FakeAnchorService` fixture lacks `decision_log`; all NCA steps, including Dispatcher and Workflow Executor, completed before that failure.
- Workflow execution is serial and fail-fast. Explicit direct-dependency output-to-input bindings are required. No retries, parallel execution, durable resume, remote workers, or Brain feedback loop are claimed.

## Latest dispatcher increment (2026-12-07)

- Added `nca/in_process_dispatcher.py`, `tests/test_in_process_dispatcher.py`, and `docs/architecture/NCA_IN_PROCESS_DISPATCHER_V0_1.md`.
- Added the dispatcher test command to the Python CI job.
- Run #400 confirmed all 10 Dispatcher tests passed. The overall workflow still failed in the separate legacy SEG-11 signed external monotonic anchor protocol test. No local checkout was available, so no local test result is claimed.
- Default object storage is ephemeral in-memory only. No schema-ref resolution, durable execution ledger integration, DAG input mapping, hard timeout, sandbox, process Worker, or remote execution is claimed.

## Bounded Learning Cycle v0.1 increment (2026-12-07)

- Existing `nca/learning_cycle.py` and `tests/test_learning_cycle.py` implement a finite numeric-rule experiment: structured observations, modulo/threshold candidate induction, discriminating probes, explicit environment execution, and append-only candidate revisions.
- Added `docs/architecture/NCA_LEARNING_CYCLE_V0_1.md` to document the real scope and non-goals. This is not open-domain article learning and does not prove candidate truth.
- Added the focused Learning Cycle test command to `.github/workflows/segmentation11-jcs.yml` (commit `d8768b2`). The workflow run triggered by that commit must be checked before claiming CI success.
- Added `nca/learning_persistence.py` and `tests/test_learning_persistence.py`: raw observations are stored as content-addressed objects/source records; each candidate's full revision history is stored in a validated claim record; a learning_event record links source and candidate claims; an append-only ledger event records archive digests and snapshot digest.
- Added replay-based recovery with global revision event ordering and consistency checks. Persistence retries with the same session ID and identical source/snapshot digests return the original records; changed content under the same session ID is rejected.
- Added `docs/architecture/NCA_LEARNING_PERSISTENCE_V0_1.md`. The archive and JSONL ledger remain separate local reference stores, not a distributed atomic transaction or cloud anchor.
- Added `tests/test_learning_persistence.py` to CI. Run #429 exposed a test fixture mismatch in the negative case; the fixture was corrected. Run #432 (ID `47808219547`) confirms the Learning Cycle, persistence/recovery, and evidence provenance focused steps all pass. Node reference passed. Overall Python job failed only at the separate SEG-11 signed external monotonic anchor test because `FakeAnchorService.decision_log` is missing; this is not an NCA focused-test failure.
- Added `nca/evidence_provenance.py`, focused tests, and `docs/architecture/NCA_EVIDENCE_PROVENANCE_V0_1.md`: same declared roots and transitive derivation dependencies are grouped; cycles and dangling parents are rejected.
- Distinct roots are labelled `DECLARED_SEPARATE_UNVERIFIED`, never "independent"; hidden shared data and undisclosed upstream dependencies are not detectable by this contract. The module is not yet wired into Learning Cycle adjudication.

## Source-grounded article interpretation contract v0.1 (2026-12-08)

- Added `nca/article_interpretation.py`: a replaceable `ArticleInterpreter` protocol plus typed concept, claim, relation, and exact source-span candidates.
- Every candidate must cite span IDs whose offsets and text are revalidated against the immutable raw article. Claims and relations must reference known concepts; all outputs remain `CANDIDATE`.
- Interpreter identity and version are checked against the returned result. No model provider, domain ontology, truth scorer, semantic parser, or automatic knowledge promotion is embedded in the core.
- Added deterministic fake-adapter tests for valid interpretation, source tampering, dangling references, prohibited promotion, and adapter version mismatch. These tests validate the contract only; they do not demonstrate actual language understanding.
- Added the new test module to the active GitHub Actions workflow.
- Next: connect these candidates to existing evidence assessment/adjudication and append-only knowledge archive, then run a real, separately identified model adapter experiment on a held-out article. Keep model-generated interpretation distinct from verified knowledge.

## Article observation and structural learning status (2026-12-08)

- Existing `nca/article_learning.py` accepts raw article Observations, performs heuristic sentence segmentation, preserves exact character offsets and source IDs, and discovers repeated surface substrings as CANDIDATE patterns.
- Existing `nca/article_context.py` groups those occurrences by exact left/right character context and computes append-only context deltas.
- These components establish traceable article ingestion and structural observation only. They do not tokenize reliably, infer word meaning, extract semantic concepts or claims, resolve coreference, detect argument structure, assess truth, or revise semantic knowledge.
- The tests existed but were absent from the active GitHub Actions workflow. Added dedicated CI steps for `test_article_learning.py` and `test_article_context.py`.
- Next core objective: build a bounded, replaceable semantic interpretation adapter and a complete article-to-knowledge experiment. Keep raw text and source spans immutable; treat extracted concepts/claims as candidates; require evidence-linked evaluation and explicit revision. Do not reuse the hard-coded sentence templates in `nca/facts.py` as a general article understanding solution.
- No claim of general natural-language understanding or autonomous article learning is made.

## Evidence assessment and claim adjudication v0.1 increment (2026-12-07)

- Added `nca/claim_adjudication.py` with explicit injected evidence evaluators and adjudication policies.
- Every evidence item must receive exactly one validated assessment. The adjudicator must return one of ACCEPTED / REJECTED / UNCERTAIN / NEEDS_MORE_EVIDENCE with rationale and valid evidence references.
- Provenance grouping is passed into the adjudication policy; same-root and declared-derivation evidence is grouped, while distinct groups remain unverified rather than proven independent.
- Added deterministic fake-evaluator tests and documentation. This is an orchestration/validation contract, not an autonomous AI evaluator or truth oracle.
- v0.1 currently returns a validated decision projection; persistence to KnowledgeArchive and append-only ledger, and explicit Brain transition integration, remain unimplemented.
- CI test step added; run result pending.

## Article interpretation to knowledge archive projection v0.1 (2026-12-08)

- Added `nca/article_knowledge_projection.py` to project one validated article interpretation into a closed portable record set: immutable source object, source record, byte-addressed evidence records, concept candidates, claim candidates, relation candidates, and an extraction learning event.
- Python character offsets are converted to UTF-8 byte offsets before writing evidence locators. The original UTF-8 article bytes are stored by content digest.
- All projected records are validated together with `validate_record_set` before archive writes. Claim-to-concept derivation is retained through provenance parent references; concepts, claims, and relations retain evidence references.
- Candidate concepts, claims, and relations remain `UNDER_REVIEW`. The projection explicitly performs no truth assessment and does not promote records to `ACCEPTED`.
- Exact retry with the same article, interpretation, timestamp, and archive is tested as idempotent. The tests also verify UTF-8 byte slicing and rejection of a mismatched article.
- Added `tests/test_article_knowledge_projection.py` to CI. Run #453 (ID `47875818151`) confirms the focused projection tests pass; overall workflow completion is still being checked.
- Important limitation: the test interpreter is deterministic fixture data. This closes the interpretation-to-archive persistence gap, but it does not demonstrate natural-language understanding, model reasoning, evidence assessment, old/new knowledge comparison, or cognitive revision. The archive remains a local reference adapter, not a distributed authoritative store.

## Evidence-grounded knowledge comparison and revision proposal v0.1 (2026-12-08)

- Added `nca/knowledge_comparison.py`: compares an explicitly selected pair of claim records using an injected comparator; it does not infer contradiction from lexical similarity.
- Requires both claims to resolve in a closed, validated record set, to carry source provenance, and to originate from distinct source records. Substantive relations (`SUPPORTS`, `CONTRADICTS`, `REFINES`) must cite evidence attached to both claims.
- Emits append-only `relation` records for comparison outcomes. `CONTRADICTS` additionally emits an `uncertainty` record and a `correction` record with action `DISPUTE`; `UNCERTAIN` emits missing-information detail without a dispute action.
- Every emitted record remains `UNDER_REVIEW`. Existing claim records and lifecycle states are not mutated. The comparison event is marked `PENDING`; no truth assessment is performed.
- Added tests for contradiction/dispute proposal, uncertainty without dispute, evidence from both claims, source distinction, and exact retry idempotency; added the focused test to CI.
- Limitation: comparator is injected and currently tested with deterministic fixtures. This validates provenance and revision mechanics, not natural-language semantic comparison or empirical truth. No automatic ACCEPTED/SUPERSEDED transition is implemented.

## Annotated claim-comparison benchmark and scoring v0.1 (2026-12-08)

- Added `tests/fixtures/claim_comparison_benchmark.json`: 10 manually annotated Chinese claim pairs covering contradiction, support, refinement, unrelated claims, scope mismatch, and temporal change.
- Added `nca/comparison_evaluation.py`: scores supplied predictions using accuracy, macro-F1, per-relation precision/recall/F1, confusion matrix, abstention rate, evidence precision, and two-sided evidence coverage.
- Added focused tests for perfect predictions, wrong relations, unsupported evidence, missing cases, duplicate evidence refs, and uncertainty abstention; added the benchmark scorer test to CI.
- This is a finite manually labeled evaluation set, not an inference engine. The starter evidence identifiers are annotation slots, not proof of source quality or independence. Labels need independent review and later expansion with adversarial and out-of-domain examples.
- No production semantic model, provider connector, model credential, or autonomous interpretation is included. The benchmark makes future model evaluation measurable; it does not itself improve language understanding.

## Validation status

- Existing observed workflow run #47747327008:
  - knowledge-record tests: passed;
  - knowledge JSON Schema tests: passed;
  - archive tests: passed;
  - Node reference job: passed;
  - Python job: failed at the separate SEG-11 test `test_concurrent_revocation_and_release_have_one_linearized_order`, because the test accesses missing `FakeAnchorService.decision_log`.
- The learning-event ledger tests were not included in that run.
- Workflow run #383 (ID `47778533610`) exposed a ledger validation-order mismatch. Commit `59839ae` corrected it.
- Workflow run #392 (ID `47779062559`) subsequently passed all NCA-specific steps: JCS golden vectors; knowledge record tests; knowledge Schema tests; archive tests; learning-event ledger tests; Capability contract tests; Capability Registry lifecycle/concurrency tests; Capability DAG tests; Capability JSON Schema validation; Execution Trace tests; and Execution Envelope JSON Schema validation.
- Run #393 (ID `47779141003`) completed with Node reference job passed. All NCA-specific steps and the legacy SEG-11 steps before external monotonic anchor passed; the final `test_concurrent_revocation_and_release_have_one_linearized_order` test failed with `AttributeError: FakeAnchorService has no attribute decision_log`. This is a separate existing SEG-11 test-fixture failure, not an NCA dispatcher failure. The dispatcher CI result is pending in the newly triggered run.
- No local checkout was available in this execution context; no local test result is claimed.

## Not implemented yet

- [x] Capability registry and version/status lifecycle (in-memory reference implementation; durable coordination pending).
- [x] Execution Envelope schema and validator (v0.1 reference implementation; CI pending).
- [ ] Persistent execution trace/event linkage and parent-child lineage (envelope references are defined; ledger integration and queryable lineage are not implemented).
- [x] Capability dependency graph and DAG cycle validation (structural compiler; execution scheduler pending).
- [x] Brain cognitive state controller v0.1 with bounded execution cycles and append-before-mutate event sink (no autonomous hypothesis/evidence policy).
- [x] In-process dispatcher v0.1 (explicit handler injection, exact-version ACTIVE gate, JSON-object I/O, content-addressed references, validated success/failure envelopes, per-version concurrency limit; ephemeral default store only).
- [x] Bounded Learning Cycle v0.1 experiment harness (finite numeric grammar only; focused tests passed in CI run #421).
- [x] Learning persistence bridge v0.1 implementation and focused recovery/idempotency tests (CI confirmation pending).
- [x] Learning Cycle candidate revision persistence and restore through KnowledgeArchive plus append-only ledger linkage (local single-writer reference adapters; cross-store atomicity pending).
- [x] Evidence provenance lineage grouping v0.1 (declaration-based only; not a proof of independence and not yet integrated into claim adjudication).
- [ ] Evidence records and provenance-aware adjudication integrated into Learning Cycle.
- [ ] Benchmark harness and first B0/B1 measurements.
- [ ] Local Worker process adapter.
- [ ] Remote Worker protocol.
- [ ] Coordinator with production atomicity, idempotency, leases, and authoritative heads.
- [ ] Remote content-addressed object storage and multi-host recovery.

## Architectural guardrails

- A Capability is a logical contract, not a process or machine.
- A Worker is an execution environment and may host multiple Capabilities.
- No network hop is introduced merely to enforce modularity.
- The Brain owns cognitive decisions; the Coordinator owns distributed coordination.
- DAG represents task dependencies; the Cognitive State Machine owns feedback loops.
- Existing knowledge archive and learning ledger remain persistence primitives; do not rewrite them as part of Capability work.
- GitHub/Gitee are versioned collaboration and replication nodes, not distributed transaction coordinators.
- No claim of general intelligence, production distributed execution, or validated performance gain follows from schema/architecture work alone.

## ClaimFrame semantic output contract v0.1 (2026-12-08)

- Added `nca/claim_frame.py` with a typed, model-agnostic frame for subject/predicate/object, polarity, modality, conditions, population and temporal scope, quantitative qualifiers, relation kind, evidence span references, and unresolved questions.
- Missing text-derived fields remain `None`; categorical uncertainty uses explicit `UNKNOWN`. The validator rejects blank values, invalid enums, duplicate qualifiers/references, missing evidence, and dangling evidence IDs when a known-span set is supplied.
- Added `schemas/nca-claim-frame.schema.json` and focused unit tests; CI runs the tests and validates the JSON Schema.
- This is an output contract only. It does not implement semantic extraction or truth evaluation. Existing `ClaimCandidate` and archive records are not migrated in this increment.

## ClaimFrame integration into article interpretation and archive v0.1 (2026-12-08)

- `ClaimCandidate` now accepts an optional `semantic_frame`; legacy candidates without a frame remain valid.
- When present, the frame must use the same claim ID, cite only evidence spans already cited by that claim, and resolve every evidence ID against the article interpretation.
- Article interpretation serialization emits the ClaimFrame's explicit schema version. Knowledge archive projection preserves the full semantic frame under claim payload qualifiers without changing the knowledge-record envelope version.
- Added integration coverage for matching claim IDs, source evidence binding, explicit unknown scope, and archive round-trip projection.
- This remains an injected-interpreter output contract. No production semantic model or provider connector is included.


## Structured semantic inference boundary v0.1 (2026-12-08)

- Added `nca/semantic_inference.py`: model/provider-neutral request and backend protocol, strict JSON ClaimFrame decoder, explicit unavailable/backend-failure semantics, backend identity/version, and raw-output digest.
- Requests carry immutable article text and exact evidence spans; spans are revalidated against source before any backend call.
- Decoder rejects duplicate JSON keys, unknown/missing fields, duplicate claim IDs, invalid frame values, and evidence IDs not present in the supplied article.
- Added fixture-backend tests to CI. These tests validate the boundary only; they do not demonstrate real model comprehension.
- No production provider adapter, network transport, API credential, retry, or enforced timeout is configured. There is no fake/heuristic fallback when backend is absent.
- Next: bind decoded frames to ArticleInterpretation ClaimCandidate records and preserve the same claim/evidence invariants through archive projection.

## Semantic backend to ArticleInterpretation integration v0.1 (2026-12-08)

- Added `interpret_article_with_backend`: validated ClaimFrames are bound to `ClaimCandidate` records using exact claim IDs and the same evidence span IDs.
- Claim candidate text is copied from the cited source excerpt(s), not invented by the adapter. Concepts and relations remain empty because the current semantic response contract does not extract them.
- The helper returns both the validated `ArticleInterpretation` and `SemanticInferenceResult`, retaining backend identity/version and raw-output digest for subsequent audit persistence.
- Added tests for successful binding, candidate validation, and rejection of evidence IDs outside the supplied source spans.
- Fixture backend tests are contract tests only. No real provider adapter, credentials, or live semantic model are configured.
- Remaining gap: persist the inference raw-output digest and backend execution metadata as a dedicated archive audit record linked to the source, claims, and extraction event.

## Semantic inference output audit persistence v0.1 (2026-12-08)

- `SemanticInferenceResult` retains raw provider output plus SHA-256, backend ID/version, article ID, and decoded ClaimFrames.
- Article projection optionally accepts this result and rejects mismatched article/backend identity, altered raw output, or frames that do not match interpretation claims before archive writes.
- Raw model output is stored as a content-addressed object and represented by an evidence audit record. The extraction learning event links to that record through `result_ref`; backend version remains on the event.
- The projection's default behavior remains backward-compatible when no inference result is supplied. The audit trail is complete only when callers pass the result returned by `interpret_article_with_backend`.
- This records what the backend returned; it does not prove that the model understood the source correctly or that the proposed claims are true.


## Article interpretation scoring refinement (2026-12-08)

- Reports conditional accuracy on attempted cases and conservative accuracy over all cases, so abstention cannot inflate apparent accuracy without its coverage cost being visible.
- Adds per-phenomenon coverage, exact-frame accuracy, and exact-evidence-match breakdowns.
- Added tests for abstention-adjusted scoring and per-phenomenon reporting.
- The six-case benchmark remains a draft requiring independent annotation review; one example per phenomenon is diagnostic only, not statistically meaningful.


## Blind article interpretation benchmark runner v0.1 (2026-12-08)

- Added `nca/article_benchmark_runner.py`. The backend receives only immutable article text and source-derived sentence spans; case IDs, phenomenon labels, gold quotations, and expected ClaimFrames remain outside the inference request.
- Uses opaque source-derived article identifiers and preserves backend identity/version, raw output, and SHA-256 per case.
- Zero returned claims are explicit abstentions. Multiple claims are rejected for v0.1 rather than silently selecting one. Backend/decoding errors remain errors, not abstentions.
- Added evidence coverage metrics separately from exact offset equality.
- Added tests for annotation isolation and unsupported multi-claim output.
- The six-case benchmark remains a draft requiring independent review. No production provider adapter or credentials are configured; fixture backends validate only the harness boundary.


## Reviewed append-only knowledge revision v0.1 (2026-12-08)

- Added `nca/knowledge_revision.py` to turn a source-grounded `CONTRADICTS` dispute proposal into an explicit review decision.
- `APPROVE_SUPERSESSION` emits a new `ACCEPTED` correction record with action `SUPERSEDE`, target/replacement claim references, and supporting evidence from both claims.
- `REJECT_PROPOSAL` emits a `REJECTED` disposition record without changing either claim.
- Both paths append a learning event and preserve prior records. Effective state is a derived projection; no old claim lifecycle field is overwritten.
- Requires an open dispute proposal, a resolvable contradictory relation, eligible claims, reviewer identity, rationale, and evidence from both claims.
- This is a review protocol, not a truth oracle. Reviewer identity is provenance metadata, not authentication; production identity verification and concurrent compare-and-swap remain unimplemented.


## Evidence-grounded conflict diagnosis and verification plan v0.1 (2026-12-08)

- Extended the v1 uncertainty record with optional structured `verification_plan`; updated the Python record validator and Draft 2020-12 JSON Schema together.
- Added `nca/conflict_diagnosis.py`: it accepts only an archived `CONTRADICTS` relation with resolvable claim endpoints and evidence, then calls an injected planner.
- The plan requires competing hypotheses with distinguishable predicted observations, independent/dependent variables, controls, protocol, decision rule, and safety constraints.
- Persists an `UNDER_REVIEW` uncertainty record and learning event. Existing claims and comparison records remain unchanged.
- It does not execute experiments, determine truth, promote claims, or provide a production semantic model. Tests use a fixture planner.


## Verification-plan pre-registration commitment v0.1 (2026-12-08)

- Verification plans now carry a canonical SHA-256 commitment over the complete plan body, excluding the commitment field itself.
- Record validation recomputes the commitment and rejects a plan whose contents changed, even if the enclosing knowledge record is re-sealed with a new record digest.
- The commitment is an integrity check, not a digital signature, identity proof, trusted timestamp, or distributed immutability guarantee. The content-addressed archive remains a local reference adapter.
- Future execution records must reference the exact immutable uncertainty/plan record digest; revisions must create a new plan record rather than mutate a registered plan.
- Added an adversarial test that alters the protocol and re-seals the outer record while retaining the old plan commitment.


## Verification execution record v0.1 (2026-12-08)

- Added an explicit-adapter verification orchestrator for COMPUTATIONAL and SIMULATION plans only. OBSERVATIONAL and INTERVENTIONAL plans are rejected before adapter invocation.
- Raw adapter outputs are stored as content-addressed objects and linked through source and evidence records; the execution learning_event records the exact plan commitment, executor identity/version, environment digest, timestamps, outcome and observation references.
- Outcomes are SUPPORTS_HYPOTHESIS, REFUTES_HYPOTHESIS, INCONCLUSIVE, or EXECUTION_FAILED. Execution failures are never converted into refutations; no result automatically promotes a claim.
- Executor and evaluator are injected callables. This is not an OS sandbox, command runner, trusted execution environment, or proof that the evaluator is correct. Production use requires a separately secured adapter and approval policy.
- The local KnowledgeArchive remains a reference adapter; run-id duplicate checks are limited to the supplied closed record set and do not provide cross-process atomic idempotency.


## Verification executor preregistration isolation hardening (2026-12-08)

- Executor and evaluator adapters now receive independent deep copies of the frozen plan and observation summaries.
- This prevents an injected adapter from mutating nested hypothesis predictions or protocol steps after pre-registration while leaving the archived plan digest unchanged.
- Added an adversarial test where the executor mutates nested plan fields and the evaluator verifies the original registered plan remains intact.


## Local verification run reservation (2026-12-08)

- Added atomic `O_EXCL` reservation keyed by frozen plan digest and run ID to prevent concurrent duplicate execution against the same local archive filesystem.
- Reservations are permanent in v0.1; a crash leaves a reserved run requiring explicit operator review. No automatic lease expiry or unsafe takeover is implemented.
- This is a same-filesystem coordination primitive only, not a distributed lock or production authority. Multi-host execution still requires a transactional coordinator with a unique constraint or compare-and-swap.


## Verification run lifecycle journal v0.2 (2026-12-08)

- Extended local run reservations with append-only lifecycle events: RESERVED (reservation only), RUNNING (executor handoff committed), and RECORDED (generated knowledge records durably written and their digests listed).
- Added status inspection that validates reservation identity and event integrity. RUNNING may mean active or interrupted; the archive does not infer a crash from elapsed time or automatically reclaim it.
- Execution writes RUNNING before invoking the adapter and RECORDED only after output records are archived. An interruption between those points remains visible for operator review. A finalization failure after record writes is surfaced explicitly and leaves the run non-reusable.
- EXECUTION_FAILED is an experiment outcome recorded under lifecycle state RECORDED; it is not a hypothesis refutation. A process crash or archive-write failure remains RUNNING and requires inspection of deterministic record IDs and archive contents.
- This is an append-only local reference journal, not a multi-host coordinator or authenticated operator-approval system. Concurrent terminal writers are unsupported; production coordination still requires transactional compare-and-swap/unique constraints and authenticated review.


## Verification run operator resolution protocol v0.3 (2026-12-08)

- Added immutable local resolution records for CONFIRM_COMPLETED, ABORT_CONFIRMED, and AUTHORIZE_NEW_RUN.
- Completion confirmation requires referenced record blobs to exist and be digest-valid. This checks archive presence, not semantic completeness; an operator must inspect whether the records cover the interrupted execution.
- Retry authorization requires a distinct new run ID. The old reservation remains permanently occupied; the new ID must be reserved separately and cannot reuse the old run.
- Resolution metadata records operator identifier and rationale, but the local adapter does not authenticate the operator, establish authority, or provide a trusted signature/timestamp. These fields are audit assertions only.
- A resolution is one-shot and immutable. Conflicting second decisions are rejected. This local filesystem protocol is not safe for multi-host coordination or concurrent privileged operators.


## Multi-claim blind article evaluation v0.2 (2026-12-08)

- The blind runner now preserves every validated ClaimFrame returned for an article; it no longer rejects multi-claim outputs or selects a single claim.
- Each predicted claim retains its own exact source evidence span offsets. Empty frame lists are explicit abstentions; inference failures remain errors.
- The evaluator supports multiple gold frames per case through `expected_frames` (the existing `expected_frame` field remains readable for older datasets).
- Added one-to-one exact frame matching with claim precision, recall, F1, unsupported-claim and missed-claim counts. Duplicate predictions cannot receive credit for one gold claim more than once. Field-level diagnostics use a separate best-overlap alignment for unmatched frames and never change exact-match claim metrics.
- Existing single-frame prediction records remain scoreable for archived-run continuity.
- Added tests for multi-claim output, unsupported extra claims, missing claims, and duplicate-match prevention.
- Limitation: the six-case annotation set is still a draft, and exact annotation agreement is not truth. The current backend tests remain fixture-only; no live model comprehension has been demonstrated.


## Article claim-relation contract v0.1 (2026-12-08)

- Added an article-local directed relation graph connecting claim IDs rather than only concept IDs.
- Supported generic discourse relations: SUPPORTS, CONTRADICTS, CAUSES, CONDITIONAL_ON, QUALIFIES, and ELABORATES. Relation modality is explicit and defaults to UNKNOWN.
- Every candidate must cite one or more known source evidence spans, resolve both claim endpoints, avoid self-reference and duplicate directed edges, and remain CANDIDATE.
- The contract validates traceability and graph structure only. It does not infer relations, prove that cited text entails a relation, or treat adjacent sentences as evidence of causality/support.
- This increment is intentionally a standalone contract; integration into the semantic backend response, ArticleInterpretation archive projection, and relation benchmark scoring remains pending. Fixture tests establish protocol behavior only, not language understanding.


## Article claim-relation semantic integration v0.2 (2026-12-08)

- Extended the strict semantic response with optional `claim_relations`; existing ClaimFrame-only payloads remain readable.
- Each relation must resolve both claim IDs produced in the same response, use a supported directed relation kind, cite known article evidence spans, and declare modality. Duplicate edges, self-edges, invalid kinds, and dangling references are rejected.
- Semantic inference results retain relation candidates, and ArticleInterpretation serializes and validates the claim relation graph separately from the legacy concept relation list.
- Archive projection writes claim-to-claim relation records using the actual persisted claim record references, relation kind, modality in the relation scope field, and source evidence references. Records remain UNDER_REVIEW; no semantic relation is auto-accepted.
- This is protocol integration, not evidence that the model correctly inferred the relation. Fixture tests validate decoding, binding, and persistence only. Relation benchmark precision/recall/F1 remains pending.


## Blind article relation benchmark scoring v0.1 (2026-12-08)

- Blind runner output now preserves claim IDs and evidence spans for each predicted claim relation.
- Benchmark annotations may optionally include `expected_relations` using gold claim indices and a directed relation kind; existing claim-only datasets remain valid.
- Relation endpoints receive credit only when both predicted endpoint claims exactly match gold claims. Unsupported endpoints, wrong relation kinds, extra edges, and missing edges reduce relation precision/recall/F1 independently of claim scores.
- Claim and relation metrics are reported separately. This avoids a model receiving a high article score merely by extracting the claims while misunderstanding their logical connections.
- Relation evidence offsets are validated against the article; semantic correctness of the relation still requires reviewed annotations and independent evaluation.


## Article argument-structure contract v0.1 (2026-12-08)

- Added nca/article_argument_structure.py: an article-local argument graph separate from generic claim-to-claim semantic relations.
- Argument nodes bind one existing claim to one or more roles: THESIS, PREMISE, SUPPORTING_EVIDENCE, COUNTERARGUMENT, REBUTTAL, QUALIFICATION, INTERMEDIATE_CONCLUSION, or UNRESOLVED. Multiple roles are permitted because an intermediate conclusion may also serve as a premise; UNRESOLVED cannot be combined with a resolved role.
- Attribution distinguishes AUTHOR_STATED, INTERPRETER_INFERRED, and UNRESOLVED. All nodes and links remain CANDIDATE and require exact source evidence spans.
- Directed links distinguish SUPPORTS, ATTACKS, QUALIFIES, and RESPONDS_TO. Both endpoints must resolve to claims represented in the graph; self-links, duplicate nodes/links, dangling claims, and unknown evidence are rejected.
- Integrated the optional graph into ArticleInterpretation serialization/validation and archive projection. Empty graphs preserve existing interpretation behavior; archived argument nodes/links remain UNDER_REVIEW.
- This is a provenance and graph-shape contract only. It does not infer argument roles, establish entailment, or demonstrate model comprehension. Benchmark scoring and real-model evaluation remain pending.


## Semantic argument-structure inference integration v0.2 (2026-12-08)

- Extended the strict semantic response with optional argument_structure.nodes and argument_structure.links; legacy frame-only and frame-plus-claim-relation responses remain valid.
- The decoder binds each argument node to a claim frame from the same response, requires evidence span IDs from the supplied article, and validates role, attribution, directed link kind, endpoints, uniqueness, and candidate-only status.
- SemanticInferenceResult retains the decoded argument graph, and interpret_article_with_backend passes it into ArticleInterpretation for the same validation and archive projection path.
- The two-value decode_semantic_response API remains backward-compatible; the extended decoder is separately named.
- Added fixture tests for successful binding, dangling claims, unknown evidence, and links whose endpoint lacks an argument node.
- This makes argument structure an available inference output, not a demonstrated capability. Fixture tests validate the protocol only; real-model accuracy and blind argument-structure scoring remain pending.


## Blind article argument-structure scoring v0.1 (2026-12-08)

- Blind runner predictions preserve argument nodes (claim ID, role candidates, attribution, evidence offsets) and directed argument links with evidence offsets.
- Benchmark cases may provide optional expected_argument_structure nodes keyed by gold claim index and links keyed by source/target gold claim indices.
- Role scoring maps predicted claim IDs to gold claims only through exact ClaimFrame matches; unsupported claims cannot earn role credit. Multiple roles on one claim are scored as separate labels.
- Argument-link scoring is independent of generic claim relations and requires both endpoints to map through exact claim matches. Direction and link kind must both match.
- Reports independent argument_role_precision/recall/F1 and argument_link_precision/recall/F1, plus supported/missed counts per case and overall.
- Legacy claim-only predictions remain scoreable with empty argument graphs. Argument evidence offsets are validated against the source article.
- Fixture tests cover perfect role/link matching, role swaps, reversed/incorrect links, dangling claims, and out-of-range evidence.
- Limitation: the current draft benchmark has no independently reviewed argument gold annotations. The scoring contract is testable, but it does not establish real-model argument comprehension.


## Independent article annotation admission gate (2026-12-09)

- The six-case article fixture remains `DRAFT_REQUIRES_INDEPENDENT_REVIEW`; it is not a qualified gold benchmark.
- Added `score_reviewed_article_benchmark`, a strict entry point that refuses draft/unreviewed benchmark packages.
- Admission requires exactly two distinct annotator identities and two distinct annotation record IDs, SHA-256 references for both source annotations, a separate adjudicator identity and adjudication-record digest, and explicit coverage of every benchmark case.
- The lower-level `score_article_interpretation` remains available for isolated synthetic unit tests and legacy evaluations; it must not be used to claim benchmark qualification.
- The gate validates review-manifest structure and references only. It cannot prove that people actually annotated independently or that the referenced records are authentic; retained review records and human process remain necessary.
- No annotation status was upgraded in this change. The current six samples remain draft until real independent review and adjudication are completed.


## Source-bound article annotation record validator (2026-12-09)

- Added `nca.article_annotation.validate_article_annotation_record` for individual annotator submissions.
- Records are bound to the exact UTF-8 source text by SHA-256; evidence uses Python Unicode code-point offsets and half-open spans.
- Validates unique claim/node/link IDs, exact claim-frame shape, in-range evidence, supported argument roles and attribution, and directed links whose endpoints have argument nodes.
- Validation returns a normalized copy and never mutates the submitted record.
- This validates record integrity and provenance references, not semantic correctness or reviewer independence. The independent-review admission gate remains a separate step.


## Pre-adjudication article annotation agreement (2026-12-09)

- Added exact-evidence-span alignment for two independent annotation records; annotator-local IDs are not used for alignment.
- Reports claim-span P/R/F1, exact ClaimFrame agreement, per-field agreement, argument-role set P/R/F1, attribution agreement, and directed argument-link P/R/F1.
- Near-overlapping spans are intentionally counted as segmentation disagreement; no fuzzy matching hides annotation differences.
- Undefined denominators remain null. The report is explicitly agreement-only and is not truth, semantic quality, or a replacement for adjudication.
