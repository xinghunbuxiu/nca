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


## Multi-reviewer revision-chain integration

The identity auditor now also exposes
`audit_hypothesis_identity_with_revision_chain`. It reuses
`NCA-SEG11-REVISION-CHAIN-ADJUDICATION-02` rather than inventing a second
review protocol. Reviewer submissions remain append-only. A disagreement remains
unresolved and leaves the identity assignment in `PROPOSED`; it contributes
nothing to semantic pooling. Only a complete, explicit adjudicator resolution
advances the effective association revision and can make an assignment
`ACCEPTED`. The adapter preserves the review ledger and its conflict/resolution
records. It adds no majority rule and no last-write-wins behavior.

This adapter currently follows the existing revision-chain contract: it does not
treat a lone or same-position submission as an implicit acceptance. That is
intentional fail-closed behavior, not a claim that reviewer consensus is itself
semantic truth.


## Append-only hypothesis version lineage

`experiments/segmentation11_hypothesis_lineage.py` introduces a separate,
versioned graph for hypothesis evolution. A version node has an immutable
`hypothesis_version_id`, a logical `hypothesis_id`, a positive version
number, and a timezone-aware creation timestamp.

- `REVISION` connects one version to the next version of the same logical
  hypothesis and must increment the version by exactly one.
- `SPLIT` connects one parent version to at least two newly identified
  hypotheses.
- `MERGE` connects at least two parent versions to one newly identified
  hypothesis.
- `RESTRUCTURE` explicitly connects multiple prior versions to multiple new
  identities.
- All targets must be created no earlier than their transition. Unknown versions,
  invalid cardinalities, identity reuse in split/merge, invalid timestamps, and
  invalid revision numbering fail closed.
- Parent links and descendants remain queryable. Historical version nodes are
  never overwritten.

This is intentionally separate from candidate surface identity lineage. It does
not move or clone occurrence assignments, rewrite prior adjudication records, or
add independent evidence. The optional identity-audit check verifies that every
currently accepted logical hypothesis has a version node; version-specific
occurrence assignment remains an explicit future integration requirement.

The tests are project-authored structural fixtures only. The module establishes
history governance, not semantic correctness or natural-language segmentation
quality.


## Version-exact accepted assignment binding

`experiments/segmentation11_hypothesis_version_binding.py` binds each accepted identity association to exactly one immutable `hypothesis_version_id`. The target version must carry the same logical `hypothesis_id`. Proposed and retracted associations cannot enter this projection. A revision, split, merge, or restructure never copies prior occurrence assignments; new assignments require explicit adjudication and a new binding. This layer does not mutate occurrence provenance or add independent evidence. Tests are project-authored controlled fixtures only; P2 natural-corpus validation remains blocked.


## Version-exact path evidence projection

`build_path_level_evidence` accepts the optional `hypothesis_version_binding` audit alongside the accepted identity audit. It validates exact association coverage and unchanged occurrence assignments, then produces `cross_observation_version_exact_hypothesis_pooled`, keyed by immutable version IDs. Distinct revisions of one logical hypothesis remain separate evidence projections; no old occurrence assignment is copied to a later revision. This is a provenance-scoped projection, not a segmentation decision or linguistic-validity claim.


The path aggregator also rechecks the binding's logical `hypothesis_id` against the referenced accepted identity association before projecting the immutable version key. This defensive check prevents a malformed or forged binding-audit payload from silently relabelling an accepted assignment. A negative controlled fixture mutates that field and requires fail-closed rejection.


## Explicit cross-hypothesis span competition signals

`experiments/segmentation11_hypothesis_competition.py` compares only occurrence assignments belonging to explicitly accepted hypothesis associations. Within the same observation and exact source snapshot, it reports equal, containing, contained, or partial span overlap between different hypothesis IDs. Unaccepted assignments, disjoint spans, and cross-observation spans do not produce signals.

A competition signal is not a rejection, ranking, merge, or winner decision. The module preserves both hypothesis identities and original occurrence IDs, does not mutate provenance, and adds no independent evidence. Its controlled fixtures validate structural reporting only; P2 natural-corpus validation remains blocked.


## Path-aware hypothesis competition

`experiments/segmentation11_path_competition.py` projects accepted hypothesis assignments onto accepted candidate arcs in each observation lattice. It counts complete paths using every accepted candidate arc in the lattice, including arcs that have not been assigned to an accepted semantic hypothesis, plus unresolved single-code-point coverage edges. Hypothesis assignments annotate competition edges; they do not define or shrink the underlying path space. For overlapping arcs assigned to different hypotheses, it reports each arc's complete-path participation count and a zero joint count, because a single monotone path cannot traverse overlapping intervals.

This is a compatibility signal, not a semantic contradiction detector: hypotheses may still be valid in different contexts, and an overlap alone does not choose a winner. Proposed-only arcs are excluded from this accepted-path audit. The module neither enumerates paths nor makes linguistic-validity claims.

The path audit also emits per-observation hypothesis-pair relations: shared occurrence assignments are explicitly marked as shared support rather than a conflict; disjoint assigned spans are marked as coexistence-possible; overlapping distinct occurrence spans are marked as mutually exclusive on a single path. These labels are structural and do not determine whether either hypothesis is linguistically correct.
