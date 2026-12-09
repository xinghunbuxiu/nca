# Evidence-triggered claim revision v0.1

## Purpose

This increment connects new evidence to an existing candidate claim through an
explicit, replaceable revision policy. It records whether the policy maintains,
refines, suspends, or retracts the candidate and preserves a digest-linked
revision chain.

## Contract

- Revision zero is always `CANDIDATE`; creating a claim does not establish truth.
- Every subsequent revision requires non-empty evidence and an injected policy.
- The policy receives detached copies of the prior revision, new evidence, and
  provenance diagnostics. The policy cannot mutate the stored prior revision.
- `MAINTAIN` preserves the proposition; `REFINE` must change it;
  `SUSPEND` preserves the proposition but marks it `UNCERTAIN`;
  `RETRACT` preserves the historical proposition and marks it `RETRACTED`.
- A retracted claim is terminal. A materially different proposition must be
  created as a new claim rather than rewriting the old one.
- Every revision links to the exact previous revision digest.
- Provenance grouping detects declared shared roots and derivation paths only.
  Distinct groups are not proof of independent evidence.
- Policy rationale and action are recorded as policy outputs, not truth
  certificates. No candidate is promoted to accepted knowledge.

## Non-goals and limitations

This is a deterministic contract and revision recorder, not an autonomous
reasoner. It does not decide whether evidence is credible, whether a source is
causally independent, or whether a proposition should change. A real model
adapter and separately reviewed evaluation corpus are still required.

## Validation

Focused tests cover immutable prior revisions, digest tampering, maintain/refine
semantics, terminal retraction, missing policy/evidence, and shared provenance.
