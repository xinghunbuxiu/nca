# SEGMENTATION-03 Interaction Protocol Gate 01

Date: 2026-12-05  
Status: PASS — exact workflow verified

## Research question

Can an inquiry be committed before a teacher response is available, and can that response become append-only evidence bound to exactly one candidate occurrence?

## Implementation

- `nca/segmentation03_interaction.py` adds `Inquiry`, `TeacherResponse`, and `Segmentation03Interaction`.
- Inquiry records bind candidate ID, observation ID, exact character span, public response alternatives, uncertainty reason, and evidence IDs.
- Inquiry evidence IDs must belong to that exact candidate occurrence (discovery evidence or prior local feedback).
- Inquiry IDs and response IDs are unique; both streams have contiguous sequence numbers and canonical SHA-256 digests.
- A teacher response is rejected unless its inquiry was already committed.
- A response is converted into the existing `OccurrenceFeedback` and appended through `CandidateRevisionJournal`; no parallel feedback store or direct state mutation was introduced.
- The response records the exact inquiry digest, feedback event, revision ID, and revision digest.
- Response scope is inherited from the committed inquiry. The response payload cannot supply a different observation or span.
- Conflicting responses remain separate events and produce the existing local CONFLICT status. UNSURE remains UNKNOWN.
- Snapshot restore verifies the existing revision journal plus inquiry/response bindings and digests.

## Controlled tests

The exact workflow [47494281646](https://github.com/xinghunbuxiu/nca/actions/runs/47494281646), job `145593771618`, tested commit `bd25a626abb192cfa389cae157c5a3236afcbe26`; all steps succeeded. The test suite ran 97/97 tests, including commit-before-answer, exact-occurrence updates, same-surface context isolation, conflict preservation, UNSURE, duplicate IDs, invalid spans, evidence scope, malformed response references, sequence checks, and snapshot tamper detection.

The synthetic runner demonstrates one inquiry followed by a controlled public teacher response. It verifies that only the addressed occurrence changes and that checkpoint replay is identical.

## Security and research limits

- This is an application-level protocol and process boundary, not an OS sandbox.
- The teacher fixture is controlled synthetic feedback, not an independent source of linguistic truth.
- No adaptive question generator has been implemented.
- No autonomous semantic learning, natural-language segmentation, or lexical grounding is demonstrated.
- Final-heldout remains `SEALED_NOT_EVALUATED`.

## Decision

Do not integrate this protocol into the general NCA cognitive core yet. First require CI, inspect the exact tested commit, then freeze a deterministic maximum-overlap inquiry-selection baseline and measure whether its questions actually reduce unresolved ambiguity per answer. Do not treat question count as progress.
