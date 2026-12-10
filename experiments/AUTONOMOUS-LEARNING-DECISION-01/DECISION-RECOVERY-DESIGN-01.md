# DECISION-RECOVERY-DESIGN-01 — Durable decision-cycle recovery contract

## Status

- DESIGN: this document defines the next recovery boundary.
- IMPLEMENTED: the current append-only event writer and recovery-state classifier only.
- NOT IMPLEMENTED: reconstruction of a decision-cycle session, review resumption, evidence artifact restoration, or cross-process continuation.
- REAL-BACKEND-VERIFIED: no production search/LLM provider is connected.

## Audit finding

The current write-ahead event stream can classify an interrupted action, but it cannot safely resume the learning decision cycle. The current event details are lossy summaries:

- `ACTION_EXECUTION_OBSERVED` stores status, artifact type names, evidence IDs, and scalar cost, but not the complete observation envelope or durable references to the raw evidence candidate bytes.
- `ACTION_REVIEWED` stores findings, next step, output IDs, cost, and reviewer/policy identity, but omits the complete outcome assessment (including usefulness and rationale) and the complete review result.
- `EVIDENCE_REVIEWED` stores criterion/verdict/policy summaries, not the full criterion assessments, evidence lineage, evaluator assessments, or adjudication payload.
- The session does not persist an immutable input snapshot containing task criteria, initial assessments and lineage, targets, action catalog, permission snapshot, budget configuration, claim proposals, and component versions.

A resume function built on these summaries would either invent missing state, rerun completed reviews, or silently substitute current policies. It must not be implemented.

## Required event contract

Keep the append-only ledger as the source of truth. Add versioned, typed event payloads; do not encode structured state into ad-hoc colon-delimited strings.

Every session must begin with one immutable `DECISION_SESSION_CREATED` event containing:

- session ID and schema version;
- task ID and immutable input snapshot digest;
- success criteria, initial assessments, initial evidence lineage;
- learning targets, gap requirements, action options, and claim proposals;
- permission snapshot and budget configuration;
- executor, reviewer, evaluator, adjudicator, and policy identifiers/versions;
- artifact archive namespace and serialization format versions.

Each stage event must be independently sufficient to reconstruct that stage's output:

1. `GAPS_DIAGNOSED`: complete diagnosis.
2. `QUESTIONS_GENERATED`: complete question plan and generator version.
3. `ACTION_SELECTED`: selected option snapshot, selected rationale, and exact relevant question snapshot.
4. `ACTION_EXECUTION_STARTED`: operation ID, idempotency key, provider ID/version, request digest, and provider lifecycle reference where applicable.
5. `ACTION_EXECUTION_OBSERVED`: complete validated observation plus content-addressed references/digests for every raw artifact and evidence candidate. Raw bytes must live in the artifact archive, not be copied into the event ledger.
6. `ACTION_REVIEWED`: complete assessment, qualification decision, reviewer/policy IDs and versions, review result, and cost record.
7. `EVIDENCE_REVIEWED`: complete assessments, lineage, adjudication outputs, evaluator/adjudicator/policy IDs and versions, and cost record.
8. `GAPS_REASSESSED`: complete resulting diagnosis and the evidence/assessment IDs used to derive it.

Every event must include a stable operation ID and an idempotency key derived from session + action + stage. Repeated stage completion must return the original stored result when the input digest matches, and reject a different result under the same operation identity.

## Recovery algorithm

Recovery is a deterministic projection over the validated event stream:

- Validate the global ledger hash chain, session-local sequence, event schemas, and transition ordering.
- Load and verify the immutable session snapshot and all referenced content-addressed artifacts.
- Rebuild completed stage outputs from stored payloads; do not call their executors/reviewers again.
- If an action has STARTED but no OBSERVED event, inspect its provider lifecycle. A terminal provider result may be reconciled into the decision session only after validating operation ID, idempotency key, provider identity/version, request digest, receipt, and archived response. UNKNOWN remains blocked for explicit external reconciliation. Never replay automatically.
- If OBSERVED exists but ACTION_REVIEWED does not, reconstruct the exact observation and run only the pending action review, using the pinned reviewer/policy version. If that version is unavailable, stop for explicit migration/review; do not silently use the latest version.
- If ACTION_REVIEWED authorizes evidence review but EVIDENCE_REVIEWED is absent, restore raw evidence from the archive and run only the pending evidence review with pinned evaluator/adjudicator/policy versions.
- If EVIDENCE_REVIEWED exists but GAPS_REASSESSED is absent, derive the diagnosis deterministically from the stored assessments and lineage, then append the missing reassessment event.
- If a stage result was computed but its event append failed, retry the stage only if the stage operation is idempotent and its input digest matches. Otherwise require manual reconciliation.
- Continue planning only after the current iteration has a complete durable terminal state.

## Cost and budget invariants

- Provider multi-dimensional usage remains in the usage-budget ledger and is never collapsed into controller scalar cost.
- Controller-stage costs must be durably recorded with the stage result, before advancing to the next stage.
- A stage's cost operation ID is unique and idempotent. Recovered stages must not charge the same cost twice.
- Budget reservation, provider lifecycle, artifact archival, and decision-stage events are not one distributed transaction. Recovery must explicitly reconcile partial commits and must not claim exactly-once execution.

## Required tests before claiming resumability

- Restart after each event boundary and reconstruct the same logical session state.
- Provider STARTED with no terminal receipt: blocked, no replay.
- Provider terminal success with missing decision OBSERVED event: reconcile without provider invocation.
- OBSERVED persisted: action reviewer invocation count remains unchanged on restart.
- ACTION_REVIEWED persisted: evidence reviewer invocation count remains unchanged on restart.
- Evidence review persisted: adjudication is not repeated on restart.
- Evidence artifact missing or digest mismatch: fail closed.
- Pinned reviewer/evaluator/policy version unavailable: fail closed; no silent version substitution.
- Stage append failure after successful computation: idempotent retry does not duplicate cost or side effects.
- Conflicting event payload for an existing stage operation ID: reject.
- Recovered and uninterrupted executions produce equivalent final diagnosis, iteration history, and cost ledger.

## Non-goals

- Distributed locking, multi-writer safety, distributed transactions, or exactly-once provider execution.
- Treating a hash chain as actor authentication or proof that an evaluator is correct.
- Automatic trust promotion of claims or knowledge.
- Connecting a real search engine or LLM provider as part of this recovery change.

## Implementation sequence

1. Add immutable session snapshot and typed, versioned event payloads.
2. Add content-addressed artifact references and integrity verification to the decision executor boundary.
3. Add idempotent stage-result persistence and cost recording.
4. Implement recovery projection and pending-stage continuation.
5. Add restart-at-every-boundary tests and compare resumed versus uninterrupted reports.
6. Only then connect a real search provider and later run the NOAA blind evaluation.
