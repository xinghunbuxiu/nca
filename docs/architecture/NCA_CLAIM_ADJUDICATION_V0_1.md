# Evidence Assessment and Claim Adjudication v0.1

## Scope

This increment adds a deterministic orchestration contract for evidence assessment and claim adjudication. It does not ship a language model, domain ontology, automatic evaluator, calibrated scoring model, or truth oracle.

## Flow

1. The caller supplies a claim and evidence descriptors.
2. An explicitly injected evaluator assesses each evidence item for quality, relevance, limitations, contradictions, missing information, and rationale.
3. An explicitly injected adjudication policy receives the claim, all assessments, and provenance groups.
4. The policy returns ACCEPTED, REJECTED, UNCERTAIN, or NEEDS_MORE_EVIDENCE, with rationale and evidence references.
5. The contract validates IDs, complete assessment coverage, decision references, and required missing-information details.

## Evidence independence guardrail

Evidence with the same declared provenance root or a declared derivation relationship is grouped. Distinct groups remain DECLARED_SEPARATE_UNVERIFIED. They are not proven independent. The number of groups is never converted into evidence weight or truth probability.

## Limitations

- Evaluator and policy are trusted injected callables; their identity/version are recorded as caller-supplied labels, not authenticated identities.
- Quality and relevance scores are not calibrated probabilities.
- This v0.1 module returns a validated decision projection. It does not yet persist assessment/decision records to KnowledgeArchive or append a learning-ledger event.
- No automatic Brain transition occurs. A caller must explicitly attach a decision reference to a Brain transition.
- No distributed transaction, coordinator CAS, signature, or external trust anchor is provided.
