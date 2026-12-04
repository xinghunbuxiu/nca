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


## Observed result

Dedicated workflow run `47293081738` passed on `d1d92c0ae83e3560e05e7b184c60a4ab3993809d`. The full threshold sweep and interpretation are preserved in [SOURCE-DIVERSITY-RESULT-01.md](SOURCE-DIVERSITY-RESULT-01.md). Threshold 5 yielded train P/R/F1 0.7164/1.0/0.8348 and held-out 1.0/1.0/1.0 for this seed; threshold 6 reduced held-out recall to 0.8958. At thresholds 7–8, recall collapsed. These results are strictly synthetic and do not establish real-world source independence.


## Exact-copy attack extension

The implementation now also records each observation's content SHA-256 on every candidate occurrence and supports `min_distinct_content_hashes`. A dedicated attack repeats byte-identical content under multiple different observation IDs and claimed source IDs. This detects exact copying, not paraphrases, near-duplicates, shared authorship, or coordinated generation. The extension is being validated by the focused workflow.


## Exact-copy attack result

The exact-copy attack passed in dedicated workflow run `47293475381`. Eight distinct claimed source IDs over byte-identical content produced candidates without the content-hash diversity guard and zero candidates when at least two distinct content hashes were required. See [COPY-ATTACK-RESULT-01.md](COPY-ATTACK-RESULT-01.md). This only detects byte-identical copies.
