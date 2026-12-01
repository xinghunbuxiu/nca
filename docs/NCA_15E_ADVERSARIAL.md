# NCA-1.5e — Adversarial Context Resolution

## Question
Can the NCA-1.5d resolver be induced to make confident unsupported decisions using stale, untrusted, incomplete, contradictory, or near-matching evidence?

## Decomposition
- Expired identity evidence and untrusted/unregistered sources.
- Incompatible types assigned to one entity.
- Similar but non-identical entity names.
- Role frames with the same relation label but different objects.
- Valid evidence retained after stale evidence is excluded.

## Decision
Keep nca/context_resolution.py as the NCA-1.5d baseline. Add an isolated policy layer in nca/adversarial_context.py; do not silently change earlier behavior or integrate with fact ingestion.

The policy accepts evidence only when its source is registered as trusted and valid_until is not earlier than the evaluation date. Contradictory type assignments and role frames that disagree on relation or object return CONFLICT.

## Reproduction
```bash
python -m unittest discover -s tests -v
python -m experiments.evaluate_adversarial_context
```
Corpus: data/nca_1_5e_adversarial_context.jsonl (16 authored cases, 5 train / 11 held-out test). Evaluation date: 2026-12-01.

## Limitations
The source registry is caller-supplied. This code does not authenticate publishers or prove evidence true. valid_until is a coarse explicit cutoff, not temporal reasoning. Entity matching remains exact-string matching. This is not evidence of broad Chinese understanding, causal discovery, or general intelligence.
