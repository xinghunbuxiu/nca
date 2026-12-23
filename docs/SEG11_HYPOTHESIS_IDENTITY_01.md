# SEGMENTATION-11: Explicit Hypothesis Identity 01

## Purpose

Separate the deterministic surface-family key from a semantic hypothesis identity.
The raw proposal bridge computes `candidate_id` as a SHA-256 prefix of the exact
surface string. That is a reproducible grouping key, not a semantic ID.

## Data model

- `candidate_id`: unchanged surface-family key; never interpreted as semantic identity.
- `hypothesis_id`: explicit, stable, adjudicator-supplied identifier. It is never
  generated from surface text and may remain unassigned.
- `association_id`: identity of one reviewed hypothesis assignment.
- Every association names an explicit `occurrence_ids` subset belonging to its
  candidate family. It does not automatically assign every occurrence in that
  family to the same hypothesis.
- One surface family may therefore have different occurrence subsets assigned to
  different hypotheses. One hypothesis may aggregate explicitly assigned occurrences
  from multiple surface families.
- Occurrences remain immutable and retain their original candidate owner and source
  provenance. This module neither clones nor rewrites occurrences.

## Lifecycle

Associations begin `PROPOSED`. Only an explicit lifecycle event may move them to
`ACCEPTED`; accepted associations may be `RETRACTED`. Stale revisions, illegal
transitions, unknown candidate/occurrence references, duplicate IDs/assignments,
cross-candidate occurrence assignment, and timezone-naive timestamps fail closed.
A retracted association remains in audit history but is excluded from the active
semantic projection.

## Evidence boundary

No surface equality creates an association. No identity association contributes an
independent root event, source, or occurrence. The semantic projection is an identity
index over explicitly accepted occurrence assignments; evidence must still be
computed from original occurrence/event lineage. Missing `hypothesis_id` never falls
back to `candidate_id`.

## Controlled fixture coverage

Tests cover same-surface/different-context assignments, multiple surface families
sharing one explicitly reviewed hypothesis, unassigned occurrences, retraction,
immutable occurrence provenance, zero evidence contribution, and fail-closed
reference/lifecycle validation.

## Claim boundary

`EXPLICIT_OCCURRENCE_LEVEL_HYPOTHESIS_IDENTITY_ADJUDICATION_ONLY_NOT_LINGUISTIC_VALIDITY`.
All fixtures are project-authored controlled fixtures. This is an identity-governance
mechanism, not evidence of natural-language segmentation quality. P2 natural-corpus
validation remains blocked.

## Path-level evidence integration

The path evidence aggregator accepts this audit as an optional explicit input and
emits `cross_observation_semantic_hypothesis_pooled` only from accepted,
occurrence-scoped assignments. It independently checks that the projection matches
the accepted association rows and that each occurrence belongs to the declared
surface-family candidate. If the identity artifact is absent, semantic pooling is
empty; the existing surface-family pooled view remains a separately labelled
sensitivity comparator, not a semantic fallback.
