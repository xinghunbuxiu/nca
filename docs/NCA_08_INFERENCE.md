# NCA-0.8: Explicit Compositional Inference

## Purpose

NCA-0.8 tests whether one small, inspectable reasoning core can combine explicit
facts under a small set of declared rules. It does not use a pretrained model,
hosted LLM, GPU, or network service at runtime.

## Typed relations

The narrow Chinese ingestion grammar maps:

- `X属于Y` to `IS_A(X, Y)`
- `X需要Y` to `REQUIRES(X, Y)`

The generic copula `X是Y` remains a separate `是` relation. It is deliberately
not guessed to mean class membership: for example, `苹果是红色的` is not
silently converted into `IS_A(苹果, 红色)`.

## Rules

1. `IS_A` is transitive over positive explicit membership facts.
2. A positive `REQUIRES` fact attached to a known superclass is inherited by a
   subject connected to that superclass through positive `IS_A` facts.

Example:

- `IS_A(猫, 动物)`
- `REQUIRES(动物, 水)`
- therefore `REQUIRES(猫, 水)` is returned as `DERIVED`, with both premises.

No rule is inferred from mere co-occurrence. Negative membership does not create
an inheritance path. A direct negative fact that opposes a derived positive
conclusion produces `CONFLICT`. Cycles are bounded by visited-node tracking.

## Chinese question interface

Only these forms are accepted:

- `X属于Y吗？`
- `X需要Y吗？`

Unsupported questions, including open-ended causal questions such as
`为什么猫需要水？`, return `UNKNOWN`.

## Result states

- `DIRECT`: an explicit fact supports the queried proposition.
- `DERIVED`: one of the declared rules supports it.
- `CONFLICT`: positive and negative proof polarities both exist.
- `UNKNOWN`: no direct fact or permitted proof exists.

Each proof includes the source facts used. Original facts are not overwritten.

## Limitations

This is a hand-written, finite grammar and two explicit inference rules, not
general Chinese understanding or an unrestricted theorem prover. It does not
resolve synonyms, pronouns, time, context, quantifiers, exceptions, or causal
claims. The tests verify implementation behavior on controlled examples; they
do not establish real-world knowledge accuracy or generalization.
