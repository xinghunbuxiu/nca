# Dialogue Fact Provenance Qualification 01

## Scope

This qualification adds a restore-time integrity check for facts whose source claims the current dialogue session's own turn namespace.

For every archived fact with a source of the form `<session_id>:turn:<sequence>`:

- the source must resolve to an immutable user turn in the same session;
- the fact's evidence must be a non-empty, exact substring of that turn's original content.

This supports both sentence-level evidence and evidence overrides that retain a larger original user utterance. It deliberately does not require the evidence to equal the entire user turn.

## Boundary

Sources outside the current session's turn namespace are treated as external/imported provenance and are not validated by this dialogue-local check. This is not proof that an external source is authentic; it means the current dialogue snapshot does not possess the source record needed to validate it.

The check does not establish semantic correctness of a parsed fact. It establishes only that the recorded evidence text is present in the immutable source observation.

## Inference boundary

The inference engine currently returns proof paths composed of existing facts and named deterministic rules. It does not persist derived facts as first-class archive records. Therefore this qualification does not claim durable derived-fact lineage. A future derived-knowledge archive must store rule identity/version and exact parent fact references, and validate the complete parent chain on restore.

## Adversarial coverage

- Reject a session-local fact whose evidence is not present in its source user turn.
- Reject a session-local fact whose source turn does not exist.
- Preserve valid sentence-fragment and whole-utterance evidence.
- Preserve external/imported facts without falsely claiming their provenance has been independently verified.

## Claim limits

Passing tests demonstrate snapshot integrity for the bounded dialogue-local source/evidence relation. They do not demonstrate open-domain language understanding, truth verification, or general conversational competence.
