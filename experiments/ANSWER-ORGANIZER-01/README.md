# Evidence-Driven Answer Organization 01

Adds a deterministic organizer after the bounded exact-proposition query engine.

- DIRECT: answer from direct archived facts, preserving source IDs and original evidence text.
- DERIVED: answer only when the typed derivation graph reports ADMITTED; retain rule proof and admitted derivation IDs/parent references.
- CONFLICT: expose competing evidence and request clarification; never select a winner.
- UNKNOWN: distinguish a supported proposition with no evidence from an unsupported question form.
- NOT_ADMITTED: never present a rule-produced conclusion whose lineage admission failed.

The organizer does not parse natural language, rank candidate answers, create facts, or claim general language understanding. Provenance proves traceability to stored observations, not external truth or source authenticity. Natural-language qualification remains blocked pending lawful, independently reviewed evaluation data.
