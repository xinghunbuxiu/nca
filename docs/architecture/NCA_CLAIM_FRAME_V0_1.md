# NCA ClaimFrame Contract v0.1

## Purpose

ClaimFrame is a versioned output contract for a future semantic interpreter. It separates proposition content from polarity, modality, conditions, population and temporal scope, quantitative qualifiers, and causal/correlational relation type.

## Semantics

- `None` means the source does not specify a field. It is not a value to be guessed.
- `UNKNOWN` is used for categorical dimensions when the interpreter cannot safely classify them.
- `unresolved_questions` records ambiguity that requires clarification or more evidence.
- Every frame must cite one or more exact evidence span IDs from the immutable source article.
- Quantitative values and units remain text-preserving; this contract does not normalize units or infer missing units.
- A causal relation must not be inferred from mere correlation. The interpreter must express `UNKNOWN` when the text does not support a distinction.

## Scope and limitations

This module validates a model-produced proposal; it does not parse natural language, generate frames, verify truth, resolve coreference, or promote knowledge. It deliberately contains no keyword rules and no fake production interpreter. The current tests validate the contract only.

The frame is not yet embedded in `ClaimCandidate` or the archive projection. That integration is a separate migration because it changes persisted claim payloads and requires versioned archive compatibility tests.
