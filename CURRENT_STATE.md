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

**Next: NCA-1.3 — Controlled comparative benchmark**

1. Use identical, documented training and held-out partitions for NCA-0.9, NCA-1.1, and NCA-1.2.
2. Include ambiguous features and controlled noise.
3. Report coverage, accuracy, selective accuracy, rule count, maximum rule length, candidate search size, and runtime.
4. Keep test examples untouched during fitting and model selection.
5. Determine whether automatic discovery improves a measurable metric, and preserve negative results.
6. Do not claim generalization beyond the tested synthetic distribution.

## Required end-of-session routine

Append the actual question decomposition, hypotheses, decision rationale, files changed, commit, tests, measured evidence, failures/corrections, limitations, next question, and learning-story seed to `docs/DEVELOPMENT_LOG.md`. Update this file. Do not claim CI success until the workflow for the latest relevant commit has completed successfully.
