# SEGMENTATION-11 Composition Transfer Experiment 01

Status: **FROZEN AUTHORED DEVELOPMENT TEST — NOT NATURAL-LANGUAGE EVIDENCE**

Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`

## Question

Can the existing SEGMENTATION-03 substring proposer discover recurring two-codepoint surface hypotheses from training text alone, then project those hypotheses into held-out texts where the learned hypotheses occur in adjacent combinations not observed as adjacent pairs during training?

This tests surface-form reuse and adjacency transfer under a deliberately controlled fixture. It does not test semantic composition or natural-language wordhood.

## Frozen fixture

File: `data/seg11_composition_transfer_fixture_v1.jsonl`

- 12 training observations, each with a unique source-family ID.
- 4 held-out target observations, each with a unique source-family ID.
- No source-family overlap.
- The authored training sequences repeat four two-codepoint strings in varied left/right contexts.
- Training contains four recurring adjacency patterns; target observations combine the recurring strings in four other pairings.
- The fixture contains no gold segmentation spans, candidate boundary labels, POS tags, lemmas, or semantic labels.
- The target texts are withheld from candidate generation; they are used only to project the frozen training inventory.

The source-family field is used by the fixture loader to verify split isolation. It is not passed to the proposer. The proposer receives only observation IDs and raw sentence strings.

## Frozen proposer configuration

- Candidate length: exactly 2 Unicode code points.
- Minimum total occurrences: 3.
- Minimum distinct training observations: 3.
- Minimum left-context diversity: 2.
- Minimum right-context diversity: 2.
- Candidate cap: 64.
- Null replicates: 32, seeds 0–31.
- Null operation: deterministic per-observation shuffle of code points within lexical runs, preserving each observation's length, code-point multiset, punctuation/whitespace positions, and observation boundary.

No thresholds are tuned using target outputs.

## Primary descriptive outcomes

1. Number of eligible/retained candidates and multi-codepoint candidates.
2. Exact target substring projection count and target abstentions.
3. Number of adjacent target candidate pairs.
4. Number of target adjacent pairs not observed adjacent in any training observation.
5. Same measures compared against the 32 frequency-preserving null replicates.
6. Exact offset-to-source-substring validation.

Overlapping hypotheses remain intact. No greedy winner or forced segmentation is introduced.

## Stop/interpretation rules

- A detected candidate is a surface hypothesis, not a word or semantic unit.
- An unseen adjacent pair means only that two projected candidate spans touch in a target and that ordered pair of candidate surfaces was not adjacent in the training inventory.
- The fixture is intentionally constructed to contain repeated units and unseen pairings. Success demonstrates the pipeline's ability to recover this construction, not independent discovery in natural language.
- No p-value or natural-language performance claim is made from this 16-observation fixture.
- P2 remains blocked until raw-text provenance, rights, derivative/reviewer permissions, split identity, and independent reviewer access are resolved.

## Reproduction

```bash
python -m unittest tests.test_segmentation11_composition_transfer -v
python -m experiments.run_segmentation11_composition_transfer
```

Outputs:
- `experiments/results/seg11_composition_transfer_01.json`
- `experiments/results/seg11_composition_transfer_01.md`
