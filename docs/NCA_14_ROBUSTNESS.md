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
