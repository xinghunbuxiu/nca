# Prototype 71 — Communicated proposition identity isolation

## Research question

Can two received messages be accumulated as evidence for one claim when their structured propositions actually express different predicates? A shared caller-supplied claim ID must not silently merge incompatible meanings.

## Change

- A receiver now binds each communicated `claim_id` to the first validated `ObservableProposition` it assesses in that session.
- Later messages using the same claim ID and an identical proposition may contribute additional locally derived evidence.
- Reusing that claim ID with a different attribute, operator, value, or unit is rejected before evidence aggregation.
- The binding is established only after local assessment succeeds; a failed or undetermined assessment does not create a partial claim binding.
- Sender-origin tokens remain provenance metadata only. They do not count as support for the proposition.

## Regression coverage

- Two messages with the same claim ID and different predicates cannot be merged.
- The first valid local measurement remains the only evidence after the conflicting reuse is rejected.
- Existing communication tests continue to cover local-measurement-only polarity and source isolation.

## Boundary

This is an integrity constraint on structured claim identity, not natural-language semantic equivalence. Equivalent propositions with different encodings are not normalized; different claim IDs can still represent semantically duplicate claims. The binding is session-local and is not yet reconstructed from a restored episode ledger.
