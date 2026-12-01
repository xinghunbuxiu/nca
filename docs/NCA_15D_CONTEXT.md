# NCA-1.5d — Context-supported nominal copula resolution

## Question

Can explicit, typed context resolve a nominal copula into class membership, identity, or a role relation while abstaining when evidence is absent and reporting conflicts?

## Protocol

A 14-row project-authored corpus has 6 training and 8 held-out test examples. The evaluator compares a no-context abstention baseline with a deterministic context resolver. Evidence is supplied as explicit entity types, identity links, or exact role frames. The resolver does not learn these facts from text; the corpus supplies them as controlled context.

Run: `python -m experiments.evaluate_context_resolution`.

## Resolution rules

- IS_A: subject has type ENTITY or INSTANCE and predicate has type CLASS.
- IDENTITY: an explicit identity/alias evidence row links subject and predicate.
- Role relation: an exact role frame matches subject and predicate and supplies the relation and owner.
- NEEDS_CONTEXT: no rule has sufficient matching evidence.
- CONFLICT: more than one distinct relation is supported.

Evidence source identifiers are retained in each result.

## Interpretation boundary

This experiment tests deterministic use of supplied typed evidence. It does not discover entity types, aliases, roles, or facts from raw Chinese text; does not verify evidence truth; and does not demonstrate broad language understanding. The training/test split is tiny and mechanism-focused. Fact-memory ingestion remains unchanged.

## Next

Expand the context contrast set across paraphrases, incomplete evidence, stale aliases, multiple candidate classes, and contradictory role frames. Only after an independently authored larger test set should this resolver be considered for integration.
