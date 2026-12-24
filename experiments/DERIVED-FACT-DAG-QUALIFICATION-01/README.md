# Derived Fact DAG Qualification 01

## Objective

Qualify multi-level symbolic derivation without inserting inferred conclusions into
the user-asserted `FactMemory`. The current archive supports only Fact parents.
This experiment specifies the next schema and lifecycle before implementation.

## Current limitation

A `DerivationRecord` stores `parent_fact_refs` only. Consequently:

- A first-level derivation can cite archived user/imported facts.
- A second-level derivation cannot cite the first derivation as a premise.
- Repeating a conclusion as a new Fact would erase the distinction between
  observed evidence and inferred evidence.
- Current reconciliation checks direct Fact parents only; there is no descendant
  invalidation because no derivation-to-derivation edges exist.

## Proposed evidence graph

Use typed, immutable node references:

- `FACT`: exact six-field Fact identity (subject, relation, object, polarity,
  evidence, source).
- `DERIVATION`: exact derivation ID plus the owning session ID.

A derivation record stores ordered `parent_refs`, not an untyped mixture of
fact dictionaries and derivation dictionaries. The node type is mandatory;
unknown types and extra/missing fields are rejected.

Keep the conclusion payload as a claim produced by the rule. It remains separate
from FactMemory and must never be treated as a user observation.

## Graph invariants

1. Every parent reference resolves to an existing node in the same session graph.
2. A derivation may reference only earlier derivation sequences. This makes the
   append-only graph acyclic by construction.
3. Parent references are unique within a derivation; ordering is preserved because
   some rule validators may be premise-order-sensitive.
4. A rule validator receives a typed, resolved premise view. It must not silently
   coerce a derived conclusion into a Fact.
5. Restore validates exact node identity, session ownership, topological order,
   rule/version support, and conclusion structure.
6. Exact duplicate derivations remain idempotent only when conclusion, rule,
   version, and the ordered typed parent references all match.
7. The existing schema remains readable. A schema migration must be explicit;
   never reinterpret old `parent_fact_refs` as the new union format implicitly.

## Status propagation

Reconciliation is a projection; it does not rewrite append-only creation records.

Proposed precedence for a derivation's own status:

- `UNVERIFIABLE`: at least one required parent reference cannot be resolved.
- `STALE`: all parents resolve, but at least one Fact ancestor has been superseded
  or at least one derived ancestor is STALE.
- `INVALIDATED`: all parents resolve and none is stale, but the exact historical
  rule validator is unavailable or no longer validates the premise/conclusion shape.
- `ACTIVE`: all parents are active and the exact historical validator succeeds.

For a node with multiple parents, one stale required parent makes the conclusion
stale. A missing parent takes precedence because the graph cannot be fully assessed.
A retired rule is not silently reinterpreted using a newer version.

## Required qualification tests

- Fact -> derivation -> derivation, with both levels ACTIVE.
- Supersede the base Fact; every descendant becomes STALE.
- Restore and reconcile the same graph; statuses remain identical.
- Missing Fact parent yields UNVERIFIABLE for the direct derivation and descendants.
- Missing derivation parent is rejected on restore (or marked UNVERIFIABLE only
  under a separately specified partial-import mode; default is strict rejection).
- Forward reference, cross-session reference, self-reference, and cycle are rejected.
- Duplicate typed parent refs are rejected; same conclusion with different lineage
  remains a distinct derivation.
- A retired historical rule invalidates only records that depend on that rule;
  descendants then become INVALIDATED unless a higher-precedence missing/stale
  condition applies.
- No derived conclusion appears in `FactMemory.all_facts` or `facts`.
- Existing schema-1 derivation snapshots remain restorable under the old reader
  or an explicit migration path, with byte-for-byte lineage preservation.

## Implementation boundary

Do not change inference behavior until the typed graph archive, restore validation,
and status propagation pass independently. Then add one bounded multi-level rule
that consumes a prior derivation, and test it end-to-end through DialogueSession
snapshot/restore. This remains symbolic rule execution, not evidence of open-domain
language understanding or general natural conversation.

## Implementation status (2026-12-24)

The first isolated implementation is in `nca/derivation_graph.py` with
`tests/test_derivation_graph.py`.

Implemented:
- Typed `FACT` and `DERIVATION` parent references with exact field validation.
- Same-session ownership and earlier-node-only derived references.
- Append-only node IDs and contiguous sequence validation.
- Restore-time reference resolution against FactMemory and earlier graph nodes.
- Descendant status propagation for superseded and missing Fact ancestors.
- Tests for two-level chains, stale propagation, unverifiable propagation,
  forged references, duplicate parents, cross-session and forward/self references.
- Derived conclusions remain outside FactMemory.

Not yet implemented:
- Rule execution over typed premise values.
- Historical rule-validator revalidation inside this graph.
- Integration into DialogueSession snapshot and automatic inference queries.
- Migration of the existing `DerivedFactArchive` schema into this graph.

Important interpretation: this graph currently qualifies lineage structure and
dependency status only. An `ACTIVE` status means all recorded parents are
currently resolvable and active; it does not prove that the named rule semantically
validates the conclusion. Do not treat this as a newly working multi-step
reasoner. The existing rule archive remains the semantic proof authority for
its current base-Fact-only rules.


## Typed semantic validation increment (2026-12-24)

Added a version-addressed validator layer in `nca/typed_derivation_rules.py`.
A resolved premise retains its FACT or DERIVATION kind, claim, and identity;
derived conclusions are never coerced into asserted Facts.

The bounded rules validate an acyclic connected positive IS_A path and an
IS_A path followed by a positive REQUIRES claim. The test qualifies a two-level
chain: asserted Facts derive an IS_A claim, then that derived claim plus another
asserted REQUIRES Fact derive a REQUIRES conclusion. `add_validated()` requires
the exact registered rule/version validator to accept the conclusion.

This remains a small symbolic rule set, not open-domain language understanding.
It is opt-in and does not migrate DerivedFactArchive or integrate with
DialogueSession persistence/query answering. Historical rule revalidation on
graph restore/reconcile remains outstanding.


## Historical semantic revalidation (2026-12-24)

The graph reconciliation projection now checks the exact node `rule_id` and
`rule_version` against a supplied typed-rule registry after lineage checks.
Status precedence is `UNVERIFIABLE > STALE > INVALIDATED > ACTIVE`.
An unavailable or rejecting historical validator invalidates the node; that
state propagates to descendants. A retained historical validator can continue
to validate an older rule version even after a newer version is introduced.
Reconciliation remains a projection and does not mutate append-only nodes.


## Restore and query-admission increment (2026-12-24)

Graph restore preserves structurally valid historical nodes for audit, including
nodes whose exact historical semantic validator is no longer available or whose
stored conclusion no longer validates against its typed premises. Restore does
not trust a persisted ACTIVE label (there is no persisted status label); callers
must recompute status with `reconcile()`.

The graph now exposes `active_conclusions()` and exact-match
`find_active_conclusions()`. Both recompute semantic and lineage status and
admit only ACTIVE nodes. STALE, UNVERIFIABLE, and INVALIDATED nodes are excluded,
including all affected descendants. This is an explicit admission API for
future query integration, not yet a natural-language answer route. It does not
insert inferred conclusions into FactMemory.


## Snapshot type-hardening increment (2026-12-24)

Restore now rejects boolean values where integer node sequences are required,
and rejects non-string node/session/rule identities before constructing graph
records. This closes Python's `bool`-is-an-`int` equality edge case in which
`True == 1` could otherwise satisfy the first node's sequence check.


## Unified exact-query projection (2026-12-24)

Added `nca/derivation_query.py` as the common exact-question evidence path.
The existing `InferenceEngine` remains the bounded rule executor. The query
projection distinguishes:

- `DIRECT`: direct FactMemory evidence; no derivation node is created.
- `DERIVED`: the inference proof is materialized as a typed graph node using
  its exact Fact parents and versioned rule validator; only ACTIVE matching
  graph conclusions are exposed as admitted lineage.
- `CONFLICT`: conflicting polarities block a determinate answer and graph
  admission.
- `UNKNOWN`: no supported proof; no graph node is created.

Repeated identical derived queries reuse the exact graph lineage node. Superseded
parents remove ACTIVE admission; a newly recomputed inference query cannot use
stale graph nodes. A fresh proof from currently active Facts may still be admitted
even if an older forged/historical node for the same claim is invalidated.

This is an exact proposition query API, not a general natural-language semantic
parser. The rule executor and graph validator remain deliberately small and
version-addressed.
