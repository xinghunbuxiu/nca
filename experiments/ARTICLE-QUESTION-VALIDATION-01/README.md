# ARTICLE-QUESTION-VALIDATION-01 — conservative context replication checks

## Research question

When a research question asks whether observed context variation recurs in independent material, can NCA check new raw articles without treating missing observations as disproof?

## Method

- Research questions retain the exact left/right context signatures that generated them.
- New raw articles are sentence-split with the existing traceable offset-preserving splitter.
- The known candidate string is searched in new sentences; its local context is measured using an explicitly supplied context window.
- Exact context signatures are classified as:
  - `REPLICATED_IN_NEW_SOURCE`: observed in at least one source not listed in the original question;
  - `SAME_SOURCE_ONLY`: observed, but only in a source already represented by the question;
  - `NOT_OBSERVED`: no match in the supplied material.
- Context signatures not in the original question are retained as novel observations.

## Critical epistemic rule

`NOT_OBSERVED` is not `CHALLENGES`, not false, and not a counterexample. The supplied material may be incomplete. The check never infers semantic meaning or truth.

## Controlled result

The fixture has four baseline contexts for “苹果”. New independent material reproduces one exact context, leaves three unobserved, and introduces one novel context. No absence-based falsification occurs.

## Limits

The checker uses exact string and fixed-width local context matching. It does not understand meanings, determine source independence beyond caller-provided source IDs, evaluate source reliability, or establish statistical generalization. A single exact match is an observation, not a validated universal rule.

## Failure archive

`CI-FAILURE-01.md` preserves a fixture-width expectation error. The correction was made in a separate commit; the original failure remains available.
