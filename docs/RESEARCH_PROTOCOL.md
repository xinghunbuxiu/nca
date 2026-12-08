# NCA Research Protocol

## 1. What counts as progress

A feature is not considered demonstrated because a hand-picked example works. Each milestone must include:

1. A precise capability statement.
2. A deterministic test dataset with its generation method documented.
3. Separate training and held-out evaluation data where applicable.
4. Baselines and ablation tests where meaningful.
5. Error cases, unknown cases, and limitations.
6. Reproducible commands and recorded environment.

## 2. Evaluation dimensions

Report these independently:

- **Accuracy:** correctness among evaluated predictions.
- **Coverage:** fraction of cases for which the system made a non-unknown prediction.
- **Calibration:** whether stated confidence matches empirical correctness.
- **Generalization:** performance on held-out compositions or distributions.
- **Robustness:** sensitivity to noise, missing facts, contradictory evidence, and reordered input.
- **Efficiency:** wall-clock time, CPU time when available, and peak memory.

Never report accuracy without coverage and dataset details.

## 3. Evidence discipline

- Store the source and provenance of each observation.
- Keep raw observations distinct from inferred concepts and rules.
- Contradictory evidence must remain inspectable.
- A confidence score is not proof.
- Co-occurrence does not establish causation.
- A causal claim requires a documented intervention or other defensible causal identification method.
- If evidence is insufficient, return an explicit unknown/undetermined result.

## 4. Synthetic versus real-world data

Synthetic data is useful for checking mechanics and controlled properties. It is not evidence of real-world language understanding. Every result must label the data as synthetic, public, or user-provided and explain any selection bias.

## 5. No hidden LLM dependency

Core tests must run offline with Python's standard library. Optional external tools may be added later, but they must not silently become required for core reasoning or evaluation.

## 6. Change acceptance

A change is accepted only when:
- tests pass locally and in GitHub Actions;
- new behavior has regression tests;
- old behavior is not silently weakened;
- limitations are updated;
- claims in documentation match observed results.
