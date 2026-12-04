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
