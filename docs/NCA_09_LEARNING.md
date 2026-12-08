# NCA-0.9: Bounded Rule Induction

## Research question

Can the single NCA core propose a simple reusable rule from repeated labeled
experience, reject a pattern contradicted by counterexamples, and apply the rule
to an unseen entity without consulting an LLM?

## Learning setup

The first experiment is deliberately narrow and supervised. Each training
example contains an entity identifier, a set of explicitly supplied symbolic
features, and one class label. The learner enumerates one-feature candidate rules:

`feature(entity) -> class(entity)`

For each candidate it records:
- support: number of training entities with that feature and class;
- counterexamples: entities with the feature but a different class;
- precision: support divided by all training entities with the feature;
- provenance: supporting training entity identifiers.

A rule is retained only when support and precision meet configured thresholds.
The defaults are minimum support 2 and minimum precision 0.8. These are
engineering thresholds, not calibrated probabilities.

## Prediction states

- `PREDICTED`: at least one retained rule fires and all fired rules agree.
- `CONFLICT`: fired rules support more than one class.
- `UNKNOWN`: no retained rule fires.

The learner never silently chooses between conflicting classes.

## Evaluation discipline

`fit()` receives training examples only. `evaluate()` accepts a separate
held-out collection and does not update the learner. The report includes:
- total examples;
- coverage;
- accuracy over all examples (unknown and conflict count as incorrect);
- selective accuracy among covered predictions.

The committed tests use a tiny synthetic dataset. It is a mechanics test, not
evidence of real-world concept learning. A future experiment must use a
larger, independently curated dataset, test feature noise and distribution
shift, compare against majority-class and memorization baselines, and tune
thresholds only on training/validation data.

## Important limits

This is one-feature supervised rule induction. It does not discover the
features from raw text, infer causality, learn arbitrary multi-step rules, or
understand natural language. Features and labels are supplied by the dataset
curator. A feature can be spurious; the counterexample threshold reduces but
does not eliminate that risk. No rule is proof of a universal truth.

## Reproduce

Run `python -m unittest discover -s tests -v` with Python 3.11+.
