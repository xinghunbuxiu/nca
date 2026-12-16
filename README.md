# NCA — Neural Cognitive Architecture

NCA is an experimental, CPU-first research project exploring a small, inspectable cognitive system that does not depend on a pretrained large language model or a hosted LLM API.

The current research focus is a learning model and an understanding model sharing one provenance-aware cognitive memory. Memory stores, retrieval indexes, and compute helpers are subordinate resources; they do not become peer agents and do not own final decisions.

## Research status

This repository is an early research prototype, not a general-purpose AI assistant. Historical NCA prototypes explored association, hypothesis scoring, active experiment selection, concept clustering, incremental memory, and body/environment simulations. Those historical experiments do not establish general language understanding, causal discovery, or general intelligence.

The current learning/understanding path supports a limited structured-proposition workflow. Its tests demonstrate specific behaviors under controlled examples; they are not evidence of human-level or general natural-language understanding.

## Principles

- No pretrained model, external LLM API, GPU, or network dependency in the core experiments.
- Keep learning and understanding as the two primary model responsibilities, sharing one traceable memory.
- Preserve original inputs, evidence provenance, uncertainty, conflicts, and historical revisions.
- Unknown is a valid result. Never turn missing evidence into confident claims.
- Distinguish association, rule induction, deduction, prediction, and causal claims.
- Every capability claim must be backed by a reproducible test and stated limitations.
- Measure correctness, coverage, generalization, runtime, and memory use separately.

## Install locally

Requires Python 3.11+. From the repository root:

```bash
python -m pip install -e .
```

## Run tests

Run the complete deterministic regression suite:

```bash
python -m unittest discover -s tests -v
```

Run the focused learning → shared memory → understanding flow:

```bash
python -m unittest tests.cognition.test_learning_understanding_flow -v
```

Run the learning/understanding core regression tests:

```bash
python -m unittest tests.test_learning_understanding tests.test_memory_accessibility -v
```

The test directory guide explains what each focused test covers and distinguishes current cognitive-core tests from historical prototype tests: [tests/README.md](tests/README.md).

## Development memory and learning journey

The project preserves research decomposition, decisions, experiments, failures, and handoff notes so development can resume accurately.

- [Current state and session handoff](CURRENT_STATE.md)
- [Development memory and working protocol](docs/DEVELOPMENT_MEMORY.md)
- [Chronological development log](docs/DEVELOPMENT_LOG.md)
- [NCA-1.2 automatic feature discovery](docs/NCA_12_FEATURE_DISCOVERY.md)
- [NCA-1.3 controlled learner benchmark](docs/NCA_13_BENCHMARK.md)
- [NCA-1.4 multi-seed/noise robustness (English)](docs/NCA_14_ROBUSTNESS.md)
- [NCA-1.4 多随机种子与噪声鲁棒性实验（中文）](docs/NCA_14_ROBUSTNESS.zh-CN.md)
- [NCA-1.5a Chinese fact corpus and annotation protocol](docs/NCA_15A_CORPUS.md)
- [NCA-1.5a 中文事实语料与标注协议](docs/NCA_15A_CORPUS.zh-CN.md)
- [NCA-1.5b Conservative Chinese intent gate](docs/NCA_15B_INTENT.md)
- [NCA-1.5b 中文表达意图门控](docs/NCA_15B_INTENT.zh-CN.md)

Research experiment commands:

- Chinese intent evaluation: `python -m experiments.evaluate_chinese_intent`
- Chinese parser evaluation: `python -m experiments.evaluate_chinese_corpus`
- Reproducible benchmark: `python -m experiments.compare_learners`
- Robustness sweep: `python -m experiments.robustness_sweep`

## Project map

- `docs/` — research protocol, architecture, and development records.
- `nca/` — core implementation.
- `experiments/` — reproducible research experiments and evaluations.
- `tests/` — automated regression tests; see [tests/README.md](tests/README.md).
- `.github/workflows/ci.yml` — automated checks on pushes and pull requests.

## License

No license has been selected yet. Until one is added, the repository is publicly readable but reuse is not granted by default.
