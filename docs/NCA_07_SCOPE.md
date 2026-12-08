# NCA-0.7: Structured Chinese Fact Memory (first slice)

## Goal

Test whether a small offline program can extract a narrow set of explicit Chinese
statements into structured facts, retain original evidence and source, and answer
narrow questions without inventing missing information.

## Implemented slice

- Deterministic patterns: \`出生于\`, \`发明了\`, \`位于\`, \`属于\`, \`包含\`, \`的首都是\`,
  \`是\`, and \`不是\`.
- Facts store subject, relation, object, polarity, original sentence, and source.
- Duplicate facts are deduplicated.
- Functional-relation conflicts are surfaced as \`CONFLICT\`.
- Uncertain language is not promoted into asserted fact memory.
- Initial questions support only \`是什么\`, \`位于哪里\`, and \`出生于哪里\`.
- JSON save/restore uses an explicit schema version.

## Explicit limitations

This is not a general Chinese parser. It does not perform word segmentation,
coreference resolution, synonym resolution, temporal reasoning, negation-scope
analysis, entity linking, or open-domain question understanding. Surface templates
can misread ambiguous sentences. A simple \`是\` pattern may capture a descriptive
phrase rather than a formal class.

The conflict rule assumes one value for \`是\`, \`位于\`, \`出生于\`, and \`首都是\`;
time and context are not modeled. Non-functional relations may have multiple values.

The prototype does not infer causality. It answers only from stored explicit
evidence. Unit tests demonstrate code behavior, not real-world language competence.

## Next experiments

1. Add a curated, legally reusable Chinese evaluation corpus with sentence-level gold annotations.
2. Measure extraction precision and recall, not only passing unit tests.
3. Add controlled ambiguity, negation, time, and contradictory-source cases.
4. Add compositional questions only after the fact schema and evaluation set are stable.
