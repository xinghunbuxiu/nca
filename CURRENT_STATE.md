# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Research phase:** CPU-first, no-foundation-model cognitive architecture experiments

## Start here at every new session

1. Read this file.
2. Read `docs/DEVELOPMENT_MEMORY.md`.
3. Read the newest entries in `docs/DEVELOPMENT_LOG.md`.
4. Inspect the latest referenced source files and GitHub Actions run.
5. Verify the repository HEAD and CI status before continuing.

## Current verified implementation milestone

**NCA-1.2 — Automatic feature discovery (implemented; CI passed)**

- Code: `nca/feature_discovery.py`
- Tests: `tests/test_feature_discovery.py`
- Scope: `docs/NCA_12_FEATURE_DISCOVERY.md`
- Code commit: `d4ddb7c4e61b0e027dfdb15b96dabfa2e623fb3a`
- Test commit: `5fb0ade4342edb56b98a4af48bd0fd0aea9629e3`
- Documentation correction commit: `1d27ef3e6cde170bc83332c47aeb652cac2b8599`
- Development log commit: `ca746dda38588bf5b05d1d326f320cdfa6677d16`
- Verified CI run #42: https://github.com/xinghunbuxiu/nca/actions/runs/46596503367 (success; tested commit bf023003b3a77b0496103e96d5386f5d2ab334d4). Subsequent commits in this session only updated handoff records.
- Synthetic mechanism expectation: the A+B pair is retained at support 3 and precision 100%; either feature alone has 75% precision and fails the 0.8 threshold. The pair score is 0.48 with complexity penalty 0.02.

## Development memory and learning-story records

- `docs/DEVELOPMENT_MEMORY.md`: persistent handoff and research rules.
- `docs/DEVELOPMENT_LOG.md`: chronological milestones, decomposition, decisions, evidence, limitations, and child-friendly story seeds.
- The historical backfill now covers NCA-0 through NCA-1.2. NCA-0–0.6 are explicitly marked as reconstructed summaries because original prototype artifacts and exact measurements are not all present in the current repository history. Do not invent missing evidence.

## Important research boundaries

Input features and labels remain externally supplied in the rule-learning milestones. These experiments do not demonstrate general Chinese understanding, causal discovery, or general intelligence. Keep one central cognitive core; learning and memory are internal capabilities, not peer agents. Do not load pretrained foundation models or call external LLM APIs in the core experiments.

## Next implementation task

**NCA-1.3 — Controlled comparative benchmark (implemented; CI passed)**

1. Benchmark: `experiments/compare_learners.py`; tests: `tests/test_benchmark.py`; protocol: `docs/NCA_13_BENCHMARK.md`.
2. Fixed disjoint partitions: 90 training rows (seed 1301) and 60 held-out rows (seed 1302), with eight nuisance features at probability 0.35.
3. Same support/precision thresholds across versions; NCA-1.1 and NCA-1.2 use maximum conjunction length 2.
4. Metrics include coverage, all-example accuracy, selective accuracy, rule count, max rule length, search size, and fit time.
5. GitHub Actions run #50 passed, including both the standard-library test suite and the benchmark command: https://github.com/xinghunbuxiu/nca/actions/runs/46597421198.
6. Exact JSON metric values have not been transcribed into a committed results table. Do not invent values; inspect the benchmark output in Actions logs or run `python -m experiments.compare_learners`.
7. Current evidence is limited to one deliberately constructed synthetic distribution; it does not establish broad superiority or language understanding.

**Next: NCA-1.4 — Multi-seed/noise-sweep robustness study**

1. Repeat comparisons across multiple deterministic train/test seed pairs.
2. Sweep nuisance-feature probabilities, including low, medium, and high noise.
3. Record each seed and each model's metrics; preserve regressions rather than averaging them away.
4. Report mean, spread, and per-seed failures for coverage, accuracy, selective accuracy, rule count, search size, and runtime.
5. Keep each test split untouched and do not tune thresholds on final test results.
6. Only then decide whether NCA-1.2's pruning/scoring should be retained or revised.

## Required end-of-session routine

Append the actual question decomposition, hypotheses, decision rationale, files changed, commit, tests, measured evidence, failures/corrections, limitations, next question, and learning-story seed to `docs/DEVELOPMENT_LOG.md`. Update this file. Do not claim CI success until the workflow for the latest relevant commit has completed successfully.
