# SEGMENTATION-11: Explicit Hypothesis Identity 01

## Purpose

Separate the deterministic surface-family key from a semantic hypothesis identity.
The raw proposal bridge currently computes `candidate_id` as a SHA-256 prefix of
the exact surface string. That is a reproducible grouping key, not a semantic ID.

## Data model

- `candidate_id`: unchanged surface-family key; never interpreted as semantic identity.
- `hypothesis_id`: explicit, stable, caller/adjudicator-supplied identifier. It is
  never generated from surface text and may be absent until reviewed.
- `association_id`: identity of one candidate↔hypothesis assertion.
- Associations are many-to-many: one surface family may map to multiple hypotheses,
  and one hypothesis may be supported by multiple surface families.
- Occurrences remain immutable and retain their original candidate owner and source
  provenance. This module neither clones nor rewrites occurrences.

## Lifecycle

Associations begin `PROPOSED`. Only an explicit lifecycle event may move them to
`ACCEPTED`; accepted associations may be `RETRACTED`. Stale revisions, illegal
transitions, unknown candidates, duplicate IDs/pairs, and timezone-naive timestamps
fail closed. A retracted association remains in the audit history but is excluded
from the active semantic projection.

## Evidence boundary

No surface equality creates an association. No identity association contributes an
independent root event, source, or occurrence. The semantic projection is an identity
index only; evidence must still be computed from the original occurrence/event lineage.
No automatic fallback from missing `hypothesis_id` to `candidate_id` is allowed.

## Controlled fixture coverage

Tests cover same-surface/multiple-hypothesis, multiple-surfaces/one-explicit-hypothesis,
unassigned candidates, retraction, immutable occurrence provenance, zero evidence
contribution, and fail-closed lifecycle validation.

## Claim boundary

`EXPLICIT_HYPOTHESIS_IDENTITY_ADJUDICATION_ONLY_NOT_LINGUISTIC_VALIDITY`.
All fixtures are project-authored controlled fixtures. This is an identity-governance
mechanism, not evidence of natural-language segmentation quality. P2 natural-corpus
validation remains blocked.
