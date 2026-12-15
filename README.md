# NCA — Neural Cognitive Architecture

NCA is an experimental, CPU-first research project exploring a small, inspectable cognitive system that does not depend on a pretrained large language model or a hosted LLM API.

The design has **one central cognitive core**. Memory stores, retrieval indexes, compute helpers, and execution machines are subordinate resources; they do not become peer agents and do not own final decisions.

## Research status

This repository is an early research baseline, not a general-purpose AI assistant. The historical NCA 0.x prototypes explored simple association, hypothesis scoring, active experiment selection, concept clustering, and incremental memory. Their demonstrations used synthetic data and do not establish language understanding, causal discovery, or general intelligence.

The next research milestone is a reproducible, testable foundation for learning structured knowledge from text while preserving evidence and uncertainty.

## Principles

- No pretrained model, external LLM API, GPU, or network dependency in the core experiments.
- One central reasoning authority; helper nodes provide bounded services only.
- Separate observations, concepts, hypotheses, evidence, and decisions.
- Unknown is a valid result. Never turn missing evidence into confident claims.
- Distinguish correlation, rule induction, prediction, and causal claims.
- Every capability claim must be backed by a reproducible test and stated limitations.
- Measure correctness, coverage, generalization, runtime, and memory use separately.

## Current baseline

The initial repository commit establishes the research protocol and CI checks. It intentionally does not claim that the future text-learning system is already implemented.

## Install locally

Requires Python 3.11+. From the repository root:

```bash
python -m pip install -e .
```

The editable install makes the `nca` package importable even when Python is launched from another working directory. To run the learning/understanding regression tests from the repository root:

```bash
python -m unittest tests.test_learning_understanding -v
```

For a quick smoke test:

```bash
python - <<'PY'
from nca.learning_understanding import LearningUnderstandingSystem

system = LearningUnderstandingSystem(individual_id="person-A")
system.learning.learn("猫属于动物。", source_id="book-A")
system.learning.learn("动物需要水。", source_id="book-B")
answer = system.understanding.answer_question("猫需要水吗？")
print(answer["status"])
print(system.validate_integrity())
PY
```

## Development memory and learning journey

The project preserves its research decomposition, decisions, experiments, failures, and child-friendly learning-story seeds so future sessions can resume accurately and the work can later become educational material.

- [Current state and session handoff](CURRENT_STATE.md)
- [Development memory and working protocol](docs/DEVELOPMENT_MEMORY.md)
- [Chronological development log and learning-story seeds](docs/DEVELOPMENT_LOG.md)
- [NCA-1.2 automatic feature discovery](docs/NCA_12_FEATURE_DISCOVERY.md)
- [NCA-1.3 controlled learner benchmark](docs/NCA_13_BENCHMARK.md)
- [NCA-1.4 multi-seed/noise robustness (English)](docs/NCA_14_ROBUSTNESS.md)
- [NCA-1.4 多随机种子与噪声鲁棒性实验（中文）](docs/NCA_14_ROBUSTNESS.zh-CN.md)
- [NCA-1.5a Chinese fact corpus and annotation protocol](docs/NCA_15A_CORPUS.md)
- [NCA-1.5a 中文事实语料与标注协议](docs/NCA_15A_CORPUS.zh-CN.md)
- [NCA-1.5b Conservative Chinese intent gate](docs/NCA_15B_INTENT.md)
- [NCA-1.5b 中文表达意图门控](docs/NCA_15B_INTENT.zh-CN.md)
- Chinese intent evaluation: `python -m experiments.evaluate_chinese_intent`
- Chinese parser evaluation: `python -m experiments.evaluate_chinese_corpus`
- Reproducible benchmark command: `python -m experiments.compare_learners`
- Robustness sweep command: `python -m experiments.robustness_sweep`

## Run tests

Requires Python 3.11+; standard library only.

```bash
python -m unittest discover -s tests -v
```

## Project map

- `docs/RESEARCH_PROTOCOL.md` — experiment rules and evaluation discipline.
- `docs/ARCHITECTURE.md` — single-core and subordinate-node boundaries.
- `nca/` — core implementation.
- `tests/` — deterministic regression tests.
- `.github/workflows/ci.yml` — automated tests on pushes and pull requests.

## License

No license has been selected yet. Until one is added, the repository is publicly readable but reuse is not granted by default.
