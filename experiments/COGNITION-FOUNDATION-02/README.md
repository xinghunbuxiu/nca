# COGNITION-FOUNDATION-02 — Raw repeated-pattern candidates

## Scope

This experiment asks a narrow question: can a deterministic, domain-neutral routine propose repeated character-span candidates directly from raw observations while preserving exact source locations and overlapping alternatives?

It does **not** attempt to infer words, concepts, semantics, grammar, or article meaning.

## Implementation

- `nca/candidate_discovery.py`: enumerates continuous substrings within configured length bounds, groups exact repeats, and emits candidates with deterministic IDs, source IDs, observation IDs, exact half-open spans, and left/right character context windows.
- `tests/test_nca3_candidate_discovery.py`: checks repeated patterns, overlapping occurrences and candidate values, provenance, Unicode offsets, context statistics, configuration validation, tamper rejection, and determinism.
- `experiments/run_cognition_foundation_02.py`: generates synthetic observations and keeps latent motif spans in a separate evaluator-only value; only raw observations are passed to the discoverer.
- `tests/test_cognition_foundation_02.py`: checks generator/evaluator separation and deterministic held-out construction.
- `.github/workflows/nca-3.0-cognition-foundation-02.yml`: focused tests and controlled experiment.

## Algorithm boundary

The first implementation is a **repeated-substring frequency baseline**. Left/right contexts are recorded as diagnostics; they do not yet affect candidate selection. Therefore this implementation does not demonstrate that contextual information improves discovery. A later experiment must compare context-aware selection against the frequency baseline on separate held-out data before claiming any lift.

All outputs remain `CANDIDATE`. Candidate repetition is surface evidence only.

## Synthetic evaluation protocol

- Seed: `20261204`
- Eight randomly generated three-character motifs
- 48 training observations and 24 held-out observations
- Independent random seeds for train and held-out compositions
- Hidden motif spans are held by the evaluator and never passed into the discoverer
- A shuffled-character negative control measures incidental repeated substrings
- Exact span precision, recall, F1, candidate count, and negative-control candidate count are reported

The generator deliberately repeats synthetic motifs. Even a perfect score only demonstrates recovery of this controlled construction, not natural language learning or real-world transfer.

## CI and experiment status

The first integrated full-suite attempt on `4ca343df6a6aff35a57cbf1804c62dc242a62137` failed one test because the context fixture requested a one-character window while asserting two-character strings. The failure is permanently preserved in [CI-FAILURE-01.md](CI-FAILURE-01.md). The test was corrected in a new commit; fresh CI and experiment results are pending.

No success claim is made until the focused workflow and full repository CI finish on the corrected HEAD.


## Baseline result and second hypothesis

The first dedicated workflow passed on `580e2df5dcd8f2583a1b769850d020260f8d52ff` (workflow run `47292144728`), but the result was a quality failure: train precision 0.2995 / F1 0.4610; held-out precision 0.3441 / F1 0.5120; recall 1.0 on both; shuffled-character negative control produced 51 candidates / 107 occurrences. Full evidence is preserved in [BASELINE-RESULT-01.md](BASELINE-RESULT-01.md).

The next implementation adds a minimum number of distinct observation IDs as a replication filter. It is not semantic context understanding. The evaluator now sweeps support thresholds 2–6 on both train and held-out and the negative control. New results are pending CI.


## Independent-observation support sweep result

The corrected evaluator API passed the focused workflow (run `47292589470`, commit `9937a74f4f2051e83ef258d56e537a92e4496c31`). Thresholds 2–6 were measured on train, held-out, and shuffled-character negative control. See [SUPPORT-SWEEP-RESULT-01.md](SUPPORT-SWEEP-RESULT-01.md) for the full table and interpretation.

The strongest held-out precision occurred at support threshold 6 (0.9368), but held-out recall fell to 0.9271 and train precision was only 0.6194. Threshold 5 had full held-out recall and 0.8421 precision, but train precision was 0.4764. This is not evidence of generalization beyond the controlled synthetic distribution. No universal threshold is selected.

A second implementation/test integration failure caused by the stale `CONFIG` import is permanently archived in [CI-FAILURE-02.md](CI-FAILURE-02.md); the corrected evaluator test passed in run `47292589470`.
