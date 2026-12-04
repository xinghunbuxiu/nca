# LEARNING-CYCLE-01 — bounded end-to-end learning cycle

## Question

Can the NCA-3.0 cognition and learning primitives be connected into a real data-flow loop rather than a stage logger?

## Scope

A deliberately finite numeric task: infer integer-to-label rules from raw tab-delimited observations, propose probes that separate competing rules, execute those probes through an explicitly injected environment, and append prediction evidence to immutable candidate histories.

## Data flow

1. Preserve each raw training row as an Observation with source and content hash.
2. Run repeated-substring discovery over raw observations. Its outputs remain surface-pattern candidates only.
3. Parse the declared integer<TAB>label task format.
4. Enumerate candidate modulo and single-threshold rules from the finite NCA-owned grammar.
5. Derive and rank probes where candidate predictions differ.
6. Execute probes through a named external environment callback.
7. Append SUPPORTS/CHALLENGES revisions for every candidate; retain all candidates and all observations.

## Explicit boundaries

- The grammar, parser, probe interval, and budget are designer-specified.
- The environment is injected and external to the learner; its output is evidence, not independently verified truth.
- The structural pattern detector does not provide semantic meaning.
- No candidate is selected as the winner; all remain unresolved.
- No probabilities, model weights, neural network training, open-domain natural-language learning, or Chinese semantic learning are claimed.
- The first implementation is a one-shot bounded cycle. Durable pause/resume across process restarts remains future work; existing ledger snapshot/replay primitives are not yet composed into a persistent cycle checkpoint.

## Validation

See RESULT-01.md for exact controlled fixture outcomes and CI run IDs. Failed attempts, if any, must be appended as separate records rather than overwritten.
