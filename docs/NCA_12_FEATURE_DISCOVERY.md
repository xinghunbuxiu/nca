# NCA-1.2 — Automatic Feature Discovery

## Research question

Can the NCA core select useful combinations from an already supplied feature vocabulary, while bounding search cost and avoiding redundant rules?

## Scope and boundary

NCA-1.2 is an internal learning capability of the single NCA cognitive core, not a separate agent. It searches supplied feature names and labeled examples. It does **not** extract features from raw Chinese text, invent labels, establish causality, or demonstrate open-domain understanding.

## Candidate generation

Given a training set with feature vocabulary size V and maximum conjunction length K, the learner enumerates every non-empty feature combination up to K:

    sum(comb(V, i) for i in 1..min(K,V))

The search is bounded by both **max_features** and **max_candidates**. If the number of combinations exceeds the configured candidate limit, fitting fails explicitly rather than silently truncating a lexicographically biased search.

For each feature combination and each observed label:

- A training row matches when it contains every feature in the combination.
- **support** counts matching rows with that label.
- **counterexamples** counts matching rows with other labels.
- **precision = support / matching_rows**.
- **coverage = support / all_training_rows**.
- **score = precision * coverage - complexity_penalty * (feature_count - 1)**.

A candidate must satisfy minimum support and precision. A qualifying simpler rule for the same label subsumes a qualifying superset, preventing needless complexity. A pair remains eligible when neither singleton is sufficiently reliable.

## Prediction and evaluation

Prediction requires every feature in a discovered conjunction. No match returns **UNKNOWN**; matching rules for different labels return **CONFLICT**. The prediction includes rule statistics and supporting entity IDs.

The evaluate() helper reads evaluation examples without changing the fitted model. It reports coverage, accuracy over all examples (uncovered and conflicting predictions count as incorrect), selective accuracy among covered examples, rule count, search size, and maximum rule length.

The evaluation helper does not split data automatically. Experiment authors must keep training, validation, and final test sets separate. In particular, final test examples must not be passed to fit() or used to choose thresholds.

## Reproducible synthetic mechanism test

The unit test constructs six examples:

| Entity group | Features | Label |
|---|---|---|
| cat, dog, eagle | feature_a + feature_b | animal |
| oak | feature_a | plant |
| fern | feature_b | plant |
| moss | unrelated | plant |

At minimum support 2 and precision 0.8, either singleton has precision 3/4 = 0.75 for animal and is rejected. The pair has support 3, precision 1.0, coverage 3/6 = 0.5, and score 0.48 when the complexity penalty is 0.02 (one extra feature). The discovered rule predicts a held-out synthetic whale with both features.

A separate three-example evaluation has one covered correct case and two uncovered cases: coverage 1/3, accuracy 1/3, selective accuracy 1.0. This is a deliberately constructed unit-test mechanism check, not a real-world benchmark or evidence of robust generalization.

## Failure controls and limitations

- Combinatorial search grows quickly; the implementation raises an error when the candidate budget is exceeded.
- A low sample count can produce unstable precision and misleadingly high scores.
- Feature names and labels remain externally supplied.
- The score is a ranking heuristic, not a calibrated probability.
- There is no automatic feature extraction, cross-validation, causal inference, online adaptation, or integration with NCA-1.0 revision yet.
- The tests do not establish superiority over NCA-0.9 or NCA-1.1 on a representative independent dataset. A controlled comparative benchmark is the next research task.

## Learning-story seed

**Analogy:** A child sorting picture cards has a box of clues. “Has wings” alone is confusing, and “has feathers” alone is also confusing. Together, the two clues may identify a bird more reliably.

**Animation storyboard:** Show mixed cards; reveal clue A and count exceptions; reveal clue B and count exceptions; combine A+B; show the evidence count; then test a new card. Show a search-budget meter that stops the search before too many combinations are tried.

**Question for learners:** If a clue pair works on the examples we have seen, what new examples should we test before trusting it?
