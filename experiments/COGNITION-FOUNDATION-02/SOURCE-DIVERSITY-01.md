# COGNITION-FOUNDATION-02 — Source diversity stress experiment

## Research question

Does requiring a repeated surface candidate to occur across multiple distinct source IDs reduce accidental pattern candidates, and what recall is lost as the source threshold rises?

This follows the observation-support sweep. Distinct observation IDs are not necessarily independent evidence: many observations may originate from one source or template. This experiment adds source-level provenance support.

## Design

- Eight synthetic source partitions per split.
- 48 train observations (six per source) and 24 held-out observations (three per source).
- Eight randomly generated three-character motifs.
- Train and held-out use distinct random seeds and new observation compositions.
- The discoverer receives only raw Observation objects and source IDs.
- Hidden motif spans are held separately by the evaluator.
- Minimum observation support remains 2; minimum distinct source support is swept from 1 to 8.
- A character-shuffled negative control is evaluated at each threshold.

## Interpretation boundary

A synthetic source ID is a bookkeeping partition, not an independent real-world authority. All sources are still produced by one generator. Source diversity is provenance diversity, not semantic agreement, truth, or independent corroboration.

The detector remains a repeated-substring baseline. No context-based semantic interpretation is introduced.
