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

## Measured results

Actions Run #85 passed the complete workflow on commit 82adfbb4117cef289ab0c32c2f0cb212b23ec9e0. On the 14-row corpus, the no-context abstention baseline matched 3/14 gold outcomes (21.43%); the context resolver matched 14/14 (100%). The split was 6/6 train and 8/8 held-out test for the context resolver. The baseline matched 1/6 train and 2/8 test cases.

The result demonstrates that the implementation follows the supplied evidence schema on this small controlled set. It does not show that the system can extract or verify the evidence itself.
