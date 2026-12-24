# SEG-11 Path-Level Evidence 01

## Purpose

Aggregate complete candidate paths by their lineage-aware evidence signatures without enumerating paths and without selecting a preferred segmentation.

## Method

For each source observation and each of four eligibility modes, dynamic programming propagates a state keyed by the sorted union of:
- independent root event IDs;
- known, unambiguous root source IDs;
- root events with ambiguous source identity;
- root events with unresolved source identity.

A candidate arc adds only its traversed occurrence's evidence projection in the default view. An unresolved source-coverage edge adds no evidence. Distinct paths with the same complete occurrence-lineage evidence signature are represented by one signature row with a path multiplicity.

## Bounded execution

The state budget applies independently to each observation and eligibility mode. If the budget is exceeded, the mode returns `STATE_LIMIT_EXCEEDED`, null complete-path and signature counts, and no partial signature list. The implementation does not silently truncate, approximate, or rank states.

## Four modes

1. Accepted candidate arcs only.
2. Proposed or accepted candidate arcs only.
3. Proposed or accepted candidate arcs plus unresolved coverage edges.
4. Accepted candidate arcs plus unresolved coverage edges.

## Interpretation boundary

Path multiplicity is a graph-topology count. Evidence signatures summarize lineage-aware support associated with paths; they are not confidence scores, token-boundary truth, or linguistic accuracy. No winner or preferred path is selected. Controlled fixtures establish implementation behavior only, not natural-language segmentation validity.


## Runner artifact

The integrated SEG-11 runner emits the machine-readable summary as
`experiments/results/seg11_path_level_evidence_01.json`, alongside the
candidate path-lattice JSON and Markdown report. The sequence-dependence
workflow uploads this file as part of its artifact bundle.

## Provenance scope

Each path signature carries the exact occurrence IDs and observation IDs that
contributed support along the traversed path. The optional pooled comparison is
reported separately and is not substituted for the default path-local result.


## Evidence-scope isolation

The default `observations` projection is observation-local: a candidate path
can inherit only the support occurrences assigned to that observation and
candidate identity. This prevents a globally reused candidate ID from silently
injecting unrelated support from another observation.

The separate `cross_observation_pooled` projection intentionally reproduces
surface-family pooling as a comparison condition. In the current bridge,
`candidate_id` is SHA-256-derived from the surface string alone. It therefore
identifies a shared surface family, not a verified semantic hypothesis: identical
strings in different contexts may have different meanings. The pooled view can
combine such occurrences and must not be interpreted as semantic agreement,
independent corroboration, or local evidence. A future cross-context semantic
pool must require an explicit adjudicated hypothesis identity and relation.
Both projections retain lineage-aware root-event resolution and the same path
eligibility modes.

The runner checks that every observation-local signature lists only its own
observation among its supporting occurrences. Explicit event-lineage parents
remain traceable through the event-lineage archive; they are not inferred from
candidate-ID equality alone.


## Path-traversed occurrence scope

The default `observations` projection is stricter than observation-local
candidate pooling: each candidate arc contributes only the exact occurrence
that the path traverses. If two occurrences share a candidate ID, choosing one
arc does not silently import the other occurrence's event or source evidence.
The `cross_observation_pooled` projection remains an explicit surface-family
comparison keyed by the current surface-derived candidate ID; it may include
support occurrences not traversed by the current path. It is not a semantic
hypothesis pool. These are different evidence questions and must not be conflated.


## Candidate identity limitation

The raw-proposal adjudication bridge currently computes `candidate_id` from the UTF-8 surface string only. The identifier is deterministic and useful for grouping equal strings, but it is not context-sensitive and does not prove that equal surfaces express the same linguistic unit or meaning. The default path projection avoids importing other occurrences. The pooled projection is therefore explicitly a surface-family sensitivity view. Cross-context semantic identity remains unresolved until a separate hypothesis identity is explicitly created and adjudicated.


## Explicit semantic-hypothesis pooled comparison

The optional `hypothesis_identity` input is accepted only when it carries the
SEG11 hypothesis-identity schema and its semantic projection exactly matches the
ACCEPTED association rows. Every assignment is occurrence-scoped and must point to
an occurrence owned by the declared surface-family candidate. The aggregator then
builds `cross_observation_semantic_hypothesis_pooled` from those accepted occurrence
assignments only. Missing identity input produces an empty semantic pooled view;
there is no fallback to surface-family pooling. The existing
`cross_observation_pooled` remains a separately labelled surface-family comparator.

The semantic pooled signatures still summarize lineage evidence, not linguistic
validity. An identity assertion does not add an event, source, or occurrence; root
event de-duplication continues to use the existing evidence-lineage accounting.

## Observation-local semantic signatures and immutable version binding

An explicit semantic hypothesis may span multiple observations, but each observation's
path signature remains local to the occurrence actually traversed in that observation.
The semantic hypothesis ID groups the comparison; it does not pool all assigned
occurrence evidence into every observation's path signature.

The optional version-exact view additionally requires the full audited hypothesis
lineage graph (version nodes and transitions). Before aggregation, the lineage is
recomputed and compared with the supplied audit; the occurrence-to-version binding
is then recomputed against that verified graph. A caller-supplied schema label or
version ID alone is insufficient. Retracted associations retain historical binding
records for audit, but are excluded from the active version evidence projection.

The identity audit itself is also recomputed from its append-only lifecycle
history, or from its revision-chain submissions and explicit resolutions when
that review mode is used. A caller cannot promote a PROPOSED association to
ACCEPTED merely by editing the projected state or the semantic projection.

Historical version bindings are retained under both review mechanisms: direct
append-only lifecycle events and the multi-reviewer revision chain. In revision-chain
mode, historical acceptance is derived only from a completed conflict resolution
whose selected state was ACCEPTED; an unresolved or stale ACCEPTED proposal does
not establish historical acceptance. The active version projection still includes
only associations whose current effective state is ACCEPTED.

Revision-chain review history is validated as a complete deterministic projection:
the submitted review ledger must exactly match the ledger recomputed from its
append-only submissions and explicit resolutions. Matching only the current
effective state and semantic projection is insufficient, because historical
acceptance controls whether a retracted association may retain a version binding.

## Versioned path-competition qualification update

The versioned path-competition audit independently replays association lifecycle
history and support-link lifecycle history before constructing the current
competition graph. It compares the complete occurrence provenance snapshots
between the path lattice and support audit; cached lifecycle states in the
lattice are not authoritative. Only currently accepted support links make an
arc eligible for current path competition. An identity association may remain
accepted while its support link is retracted; in that case the identity record
is retained, but the retracted arc is absent from the current path graph.

Version assignments are explicit and version-exact. Historical assignments
remain in the audit record, while non-leaf versions and retracted associations
do not enter the current projection. Revision versions of one logical
hypothesis are not treated as competing logical hypotheses, and split/merge
targets receive no inherited occurrence assignments.

A mixed-history regression now covers a retracted, explicitly version-bound
association alongside a never-accepted, unbound proposal. Historical output
sorting treats an absent version binding as an explicit unbound value rather
than attempting to compare null with a version identifier.

Qualification evidence for this update:
- Commit `79852b36b3c648ba44e411a597581772c03a91e3`: null-safe historical assignment ordering.
- Commit `d02662913ee34191306c324ed01a644fffc814f2`: mixed bound/unbound history regression.
- NCA CI run `51495774869`: 93/93 steps passed.
- SEGMENTATION-11 JCS run `51495774829`: Python 87/87 and Node 13/13 passed.

These checks qualify the controlled-fixture implementation and provenance
replay only. They do not establish natural-language segmentation accuracy,
wordhood, or external reviewer agreement.

## Sequence-dependence null-control effectiveness audit

The sequence-dependence diagnostic now records, for every frequency-preserving
within-observation lexical-run shuffle, both the number of training observations
changed and the number of code-point positions changed. It also marks a replicate
as a no-op when the shuffled training input is byte-for-byte unchanged at every
code-point position, and reports effective versus no-op replicate totals.

This is a control-quality disclosure, not a change to the primary endpoint or
its thresholds. No-op replicates remain visible in the null sample rather than
being silently discarded or replaced. The report exposes the changed-observation
and changed-position distributions so that a reader can assess how much order
disruption actually occurred in each replicate.

The audit still preserves per-observation code-point length, each lexical run's
character multiset, non-lexical positions, and observation boundaries. It does
not make the shuffled controls linguistically plausible, and it does not turn
the project-authored corpus into natural-language evidence. P2 remains blocked
pending a separately approved natural-source eligibility and annotation review.
