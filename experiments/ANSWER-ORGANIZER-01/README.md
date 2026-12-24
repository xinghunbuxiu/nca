# Evidence-Driven Answer Organization 01

Adds a deterministic organizer after the bounded exact-proposition query engine.

- DIRECT: answer from direct archived facts, preserving source IDs and original evidence text.
- DERIVED: answer only when the typed derivation graph reports ADMITTED; retain rule proof and admitted derivation IDs/parent references.
- CONFLICT: expose competing evidence and request clarification; never select a winner.
- UNKNOWN: distinguish a supported proposition with no evidence from an unsupported question form.
- NOT_ADMITTED: never present a rule-produced conclusion whose lineage admission failed.

The organizer does not parse natural language, rank candidate answers, create facts, or claim general language understanding. Provenance proves traceability to stored observations, not external truth or source authenticity. Natural-language qualification remains blocked pending lawful, independently reviewed evaluation data.

 
## Multi-turn context and clarification continuation

The dialogue shell now records an unresolved anaphoric question as a pending clarification episode. Its state contains the exact original question, the immutable user-turn ID that triggered clarification, and the candidate subject list. A subsequent explicit response such as "我指猫" may resume the original bounded query only when the subject is among the candidates (or, when no candidates were available, among currently active known subjects).

On successful resolution, the result records the normalized question, the original question, the cue-turn anchor, the clarification-turn ID, and the `USER_CLARIFICATION` resolution mode. The clarification utterance is retained as a raw observation but is not independently promoted to a fact. Pending clarification state is included in snapshots and validated against the immutable source turn on restore.

This is a narrow, explicit clarification protocol, not general conversational reference resolution. Unsupported clarification wording, unknown subjects, and unresolved candidates do not authorize a guessed answer. Automated tests cover completion, rejection boundaries, and snapshot/restore continuity.
