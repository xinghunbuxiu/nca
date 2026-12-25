# Distributional Boundary Learner 01

Status: IMPLEMENTED / CI PENDING

## Research question

Can NCA discover recurring variable-length expression candidates from raw,
unlabeled text using low-compute distributional evidence, without a supplied
dictionary, tokenizer, pretrained model, or human boundary labels?

## Mechanism

- Enumerate substrings of lengths 2–5 from raw observations.
- Estimate internal cohesion with the minimum pointwise mutual information
  across every internal split.
- Estimate left/right contextual flexibility with character-context entropy.
- Rank candidates using cohesion, context entropy, and distinct-observation
  support.
- Preserve every overlapping occurrence as a competing hypothesis.

The score is a ranking heuristic, not a probability or lexical confidence.
The learner does not force a single segmentation and does not infer meaning.

## Required evaluation

Compare against the frozen frequency-only and longest-match baselines on the
same held-out material. Report exact-span and boundary metrics, candidate
coverage, false proposals on unknown cases, and runtime/memory. Keep synthetic
and natural-source results separate. Do not inspect final-held-out labels while
choosing parameters.

## Current boundary

This is a real unsupervised statistical learner over raw strings, but it is
only a candidate-boundary discovery mechanism. It does not yet demonstrate
Chinese lexical segmentation, semantic grounding, sentence understanding, or
normal conversation. Its first test suite checks deterministic behavior,
variable-length recurrence, source offsets, and overlap preservation; CI must
pass before any performance claim.
