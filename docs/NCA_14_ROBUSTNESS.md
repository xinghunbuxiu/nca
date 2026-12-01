# NCA-1.4 — Multi-seed and noise robustness

## Research question

Does the NCA-1.2 automatic feature-discovery learner retain its measured behavior when the deterministic synthetic data generator changes random seeds and nuisance-feature noise levels, or was the NCA-1.3 result specific to one constructed split?

## Protocol

Run:

```bash
python -m experiments.robustness_sweep
```

The default sweep uses five paired train/test seed pairs:

- Training seeds: 2101–2105
- Held-out seeds: 3101–3105
- Nuisance-feature probabilities: 0.0, 0.2, 0.35, 0.5, 0.7
- Three balanced groups, 30 training rows and 20 test rows per group
- Eight independently sampled binary nuisance features
- Shared learner thresholds: minimum support 4, minimum precision 0.8
- Maximum conjunction size 2 for NCA-1.1 and NCA-1.2

This yields 25 independently reported seed/noise scenarios. Each scenario creates train and test data with distinct seeds and verifies entity-ID disjointness. The test partition is only passed to evaluation, never to fit. All three learners see the same training rows and the same held-out rows within a scenario.

The noise probability is a parameter of the shared deterministic generator. Existing NCA-1.3 behavior remains unchanged because its default remains 0.35.

## Outputs

The JSON report preserves every scenario and each model's:

- coverage, accuracy, and selective accuracy
- rule count and candidate search size
- fit time in milliseconds (descriptive only; machine-dependent)

It also reports mean, population standard deviation, minimum, and maximum for each metric, plus per-scenario comparison flags and aggregate pass rates for:

- NCA-1.1 coverage/accuracy greater than NCA-0.9
- NCA-1.2 coverage/accuracy greater than NCA-0.9
- NCA-1.2 matching NCA-1.1 coverage and accuracy
- NCA-1.2 using no more rules than NCA-1.1

Comparison flags are observations, not success criteria. The sweep deliberately does not assert that one learner must win. A regression is retained in the report rather than hidden or used to alter the generator, thresholds, or held-out examples.

## Interpretation boundaries

This is still a synthetic mechanism study. Nuisance features are independent additions; this does not test adversarial corruption, missing core signals, class imbalance, realistic language, or real-world distribution shift. The random seeds are deterministic repetitions of one data-generation family, not independent evidence across unrelated tasks. Aggregate means can conceal failures, so inspect `per_scenario` before interpreting summaries. Runtime depends on the runner and is not an energy measurement.

No pretrained foundation model or external LLM API is used.

## Learning-story seed

Give three sorting teams the same picture-card rules. Repeat the game with different card shuffles and with more distracting stickers on the cards. Keep every round's score visible, not just the average. Some rounds may expose a weakness that the average hides.

Animation scenes: clean cards at noise 0.0; a few distracting stickers at 0.2; medium distractions at 0.35; heavy distractions at 0.5 and 0.7; a results wall showing every round, including losses.

Question for learners: If a team wins on average but loses badly in some rounds, can we call its method reliable?


## Observed CI results (2026-12-01)

The full 25-scenario sweep was executed by GitHub Actions run #58 on commit `237903e7dad968d2245601d42fcc59b326bdd19f`. The exact JSON output, including every scenario and model metric, is preserved at [`experiments/results/nca_1_4_robustness.json`](../experiments/results/nca_1_4_robustness.json).

### Aggregate held-out metrics

| Model | Accuracy mean (population SD) | Coverage mean (population SD) | Selective accuracy mean | Mean rule count |
|---|---:|---:|---:|---:|
| NCA-0.9 | 0.6667 (0.0000) | 0.6967 (0.0550) | 0.9622 | 1.40 |
| NCA-1.1 | 0.9347 (0.0750) | 0.9347 (0.0750) | 1.0000 | 13.12 |
| NCA-1.2 | 0.9347 (0.0750) | 0.9347 (0.0750) | 1.0000 | 3.92 |

NCA-1.2 and NCA-1.1 had identical coverage and accuracy in all 25 scenarios. NCA-1.2 used no more rules in all 25 scenarios; its mean rule count was about 70.1% lower (3.92 versus 13.12). This is evidence that the pruning step reduced the number of retained rules on this generated task, not proof that it reduces general reasoning complexity.

### Per-scenario comparison rates

| Comparison | Scenarios | Rate |
|---|---:|---:|
| NCA-1.1 accuracy greater than NCA-0.9 | 25/25 | 100% |
| NCA-1.2 accuracy greater than NCA-0.9 | 25/25 | 100% |
| NCA-1.1 coverage greater than NCA-0.9 | 23/25 | 92% |
| NCA-1.2 coverage greater than NCA-0.9 | 23/25 | 92% |
| NCA-1.2 matches NCA-1.1 coverage and accuracy | 25/25 | 100% |
| NCA-1.2 rule count no greater than NCA-1.1 | 25/25 | 100% |

### Regressions preserved

Two scenarios did not show a coverage improvement over NCA-0.9:

- Train seed 2101 / test seed 3101, nuisance probability 0.35: NCA-0.9 coverage 0.8667 and accuracy 0.6667; NCA-1.1 and NCA-1.2 coverage 0.75 and accuracy 0.75.
- Same seed pair, nuisance probability 0.5: NCA-0.9 coverage 0.8167 and accuracy 0.6667; NCA-1.1 and NCA-1.2 coverage 0.80 and accuracy 0.80.

In both cases the combination learners abstained on more test examples, improving accuracy while reducing coverage. This is a real trade-off, not an implementation failure to hide. NCA-1.2 matched NCA-1.1 and retained fewer rules in both cases.

### Interpretation

Within this one synthetic data-generation family, the combination learners' accuracy advantage was stable across the tested seeds and noise levels. Their coverage advantage was not universal. NCA-1.2's pruning behavior was stable relative to NCA-1.1 for these scenarios.

This still does not establish performance on unrelated distributions, real language, missing or corrupted core signals, adversarial examples, causal reasoning, or general intelligence. Five paired seeds and five nuisance rates are a useful stress test, not a broad statistical guarantee. Fit-time averages (about 1.91 ms for NCA-1.1 and 1.94 ms for NCA-1.2 on this runner) are environment-dependent and should not be treated as a meaningful performance difference.
