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
