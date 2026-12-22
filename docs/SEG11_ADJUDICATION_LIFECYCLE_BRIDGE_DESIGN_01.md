# SEG-11 Adjudication Lifecycle Bridge 01

## Purpose
Connect immutable multi-reviewer submissions and explicit conflict resolutions to the existing candidate-occurrence support-link lifecycle.

## Contract
- Reviewer submissions and conflict records remain in the revision-chained adjudication ledger.
- Only explicit resolution records are translated into lifecycle events.
- The adjudicator is recorded as reviewer; resolution rationale and evidence references are carried forward.
- The generated lifecycle event uses the same expected revision and advances exactly one revision.
- Existing lifecycle transition policy remains authoritative. A resolution that proposes an illegal lifecycle transition fails closed; the bridge does not bypass or weaken the transition graph.
- Unresolved conflicts generate no lifecycle events and do not mutate active support.
- The adjudication effective state/revision and lifecycle effective state/revision must match.
- New-revision submissions must occur after the prior resolution; stale older-revision submissions remain retained but inert.

## Scope boundary
Controlled fixtures validate audit-state integration only. They do not establish segmentation quality, linguistic correctness, or natural-corpus performance.
