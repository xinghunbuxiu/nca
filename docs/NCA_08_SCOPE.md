# NCA-0.8: Explicit Compositional Inference

## Research question

Can the single NCA core combine a small number of typed, evidence-backed facts
using explicit rules, while preserving proof provenance and refusing unsupported
conclusions?

## Typed fact vocabulary in this experiment

- `IS_A(subject, class)`: explicit class membership or subclass relation.
- `REQUIRES(subject, object)`: an explicitly recorded requirement.

These typed relations are deliberately separate from the NCA-0.7 Chinese
surface parser. The current parser's generic `是` relation is ambiguous and
must not be silently reinterpreted as `IS_A`.

## Implemented rules

1. `IS_A` transitivity: if A IS_A B and B IS_A C, derive A IS_A C.
2. Requirement inheritance: if A IS_A B and B REQUIRES X, derive A REQUIRES X.

Only positive IS_A edges participate in these rules. Negative class membership
does not establish a path. No rule is applied to unrelated relations.

## Result states

- `DIRECT`: one or more matching stored facts support the proposition.
- `DERIVED`: an explicit rule and a complete proof path support it.
- `CONFLICT`: both positive and negative proofs exist for the exact proposition.
- `UNKNOWN`: no direct or supported derived proof exists.

Each proof contains the original facts, including their evidence and source.
Derived results are returned by the engine and are not written back into the
original fact memory.

## Limitations and evaluation boundary

This is a deterministic rule engine over typed facts, not open-domain Chinese
understanding. It does not decide whether a real-world assertion is true, learn
rules automatically, infer causality, resolve exceptions, or reason over time,
quantifiers, or context. The requirement inheritance rule is a declared
experimental assumption, not a universal law: real-world rules may have
exceptions and should eventually carry scope and defeasibility.

Tests establish implementation behavior on constructed examples only. They
do not demonstrate general intelligence or real-world reasoning accuracy.
