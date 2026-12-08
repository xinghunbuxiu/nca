# NCA-1.3 — Controlled Comparison of Rule Learners

## Research question

On the same fixed synthetic training and test partitions, does bounded conjunction learning improve held-out coverage and accuracy over single-feature rules? Does NCA-1.2's redundant-rule pruning reduce model size relative to NCA-1.1 without reducing measured test performance?

## Compared systems

- **NCA-0.9:** RuleLearner; one feature per rule.
- **NCA-1.1:** CombinationRuleLearner; exhaustive conjunctions up to two features.
- **NCA-1.2:** FeatureDiscovery; same maximum conjunction length, with complexity scoring and same-label superset pruning.

All three receive the exact same Example training rows, labels, and feature names. All use minimum support 4 and minimum precision 0.8. The maximum conjunction length for NCA-1.1 and NCA-1.2 is 2. NCA-1.2 uses its default complexity penalty 0.02. There is no tuning on the test set.

## Dataset and split

The executable experiment is experiments/compare_learners.py and is deterministic:

- Training: 90 examples (30 per group), generated with seed 1301.
- Held-out test: 60 examples (20 per group), generated with seed 1302.
- Target examples contain both signal_a and signal_b.
- Negative-A examples contain signal_a and negative_marker.
- Negative-B examples contain signal_b and negative_marker.
- Eight independent nuisance features are each added with probability 0.35 using the seeded random generator.
- Train and test entity identifiers are disjoint. Only training examples are passed to fit().

The target concept is intentionally conjunctive: neither signal alone uniquely identifies the target, but their conjunction does. The negative marker is an easy single-feature rule for the other class. Nuisance features create controlled irrelevant variation.

## Metrics

Every learner is evaluated on the same 60 held-out examples:

- **Coverage:** fraction receiving a single-label prediction; UNKNOWN and CONFLICT are uncovered.
- **Accuracy:** correct predictions divided by all test examples; UNKNOWN and CONFLICT count as incorrect.
- **Selective accuracy:** correct predictions divided by covered predictions.
- **Rule count** and **maximum rule length**.
- **Candidate search size:** vocabulary size for NCA-0.9; number of enumerated combinations up to length two for NCA-1.1 and NCA-1.2.
- **Fit time:** wall-clock milliseconds measured with perf_counter_ns; environment-dependent and not a stable cross-machine speed claim.

Run:

    python -m experiments.compare_learners

The command prints a JSON report with seeds, split sizes, thresholds, all metrics, and an interpretation boundary. Unit tests also verify reproducibility, disjoint partitions, equal evaluation sizes, and the expected comparison relationships.

## Evidence and interpretation

The benchmark is executable and included in CI tests. Its measured JSON output must be captured from an actual run before publishing exact metric values. Do not substitute unit-test expectations for measured output. The tests assert that both conjunction learners improve coverage and accuracy over NCA-0.9 on this deliberately constructed distribution, and that NCA-1.2 does not lose coverage/accuracy relative to NCA-1.1 while pruning no more rules than NCA-1.1.

These expectations are specific to the designed distribution. The dataset deliberately contains a conjunction signal, so this experiment checks whether the implementations recover that signal under nuisance variation; it does not establish broad superiority, natural-language understanding, or real-world generalization.

## Limitations and next experiments

- Only one fixed seed pair and one synthetic data-generating process are used.
- Nuisance features are random binary indicators; this is not a comprehensive noise model.
- No repeated-seed confidence intervals, cross-validation, class-imbalance study, distribution shift, or real-world corpus is included.
- Runtime depends on the runner and is reported descriptively only.
- The benchmark does not measure energy consumption or memory use.

If the controlled test passes, the next step should be repeated seeds and varied noise rates, then preserve any seed where the newer learner loses.

## Learning-story seed

Three sorting teams receive the same picture cards. One team uses one clue at a time; another tries pairs of clues; the third also removes pairs that add no new information. All teams are tested on the same unseen cards. A stopwatch and a “cards correctly sorted” counter are shown side by side.

Question for learners: Is a team better because it makes more rules, or because its rules work on new cards with less unnecessary complexity?
