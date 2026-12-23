# SEG-11 Raw Proposal Adjudication Bridge 01

## Purpose

Connect the raw-substring proposal adapter to the existing candidate-occurrence support-link lifecycle without bypassing human adjudication.

## Materialization rules

- Recompute and verify the proposal input digest from the exact training texts, target texts, and caller-supplied training-context map.
- Verify each target source digest and every proposed span against the exact Unicode-code-point source snapshot.
- Give each target span a deterministic occurrence identity and a candidate identity derived from its proposed surface.
- Materialize target spans as support links in the lifecycle's initial `PROPOSED` state.
- Do not create lifecycle events. No candidate becomes active merely because a proposal exists.
- Keep training matches in a separate `proposal_training_evidence` ledger. These rows retain observation ID, context ID, optional source/event IDs, source digest, and exact offsets, but are explicitly not accepted support links.
- Preserve abstentions as first-class outputs with their original reason.
- Preserve overlapping spans as separate occurrence records; no greedy collapse or forced single winner is introduced.

## Evidence semantics

Training substring frequency is used only by the proposal heuristic to produce candidate surfaces. It is not converted into independent root-event counts, and training matches are not silently attached as accepted support. The bridge does not infer context independence from distinct context labels. Source/event identifiers are optional caller-supplied provenance, not synthesized identities.

## Adjudication boundary

A downstream reviewer must use the existing append-only lifecycle/revision-chain path to submit and explicitly resolve a decision. Only an explicit valid lifecycle transition to `ACCEPTED` can activate a support link. Rejection, unresolved disagreement, and abstention remain visible. This bridge itself never adjudicates.

## Claim boundary

The controlled fixture tests deterministic identity, provenance propagation, exact offsets, leakage-digest verification, and fail-closed state materialization. It does not establish natural-language segmentation correctness, lexical validity, semantic interpretation, or P2 corpus quality.

## Explicit lifecycle application

The bridge accepts an optional `lifecycle_events` list. An empty list leaves every materialized link at `PROPOSED` with revision 0 and produces no active accepted support. A non-empty list is passed through the existing revision-checked candidate support-link lifecycle validator; it must include the complete reviewer, decision, timestamp, rationale, evidence-reference, source-state, and expected-revision metadata required by that validator. Only valid explicit transitions can change link state. This is a lifecycle event interface, not a substitute for the append-only multi-reviewer revision-chain resolution workflow.
