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

**NCA-1.1 — Bounded combination-rule learning**

- Code: `nca/combination.py`
- Tests: `tests/test_combination.py`
- Scope: `docs/NCA_11_COMBINATION.md`
- Verified commit: `31215ca27bbe2ca2c81daa46888f7e8fbcca7921`
- Verified CI: https://github.com/xinghunbuxiu/nca/actions/runs/46593509769
- Synthetic test observation: A+B was retained at support 3 and precision 100%; either feature alone had 75% precision and failed the 0.8 threshold.

## Development memory and learning-story records

- `docs/DEVELOPMENT_MEMORY.md`: persistent handoff and research rules.
- `docs/DEVELOPMENT_LOG.md`: chronological milestones, decomposition, decisions, evidence, limitations, and child-friendly story seeds.
- The historical backfill now covers NCA-0 through NCA-1.1. NCA-0–0.6 are explicitly marked as reconstructed summaries because original prototype artifacts and exact measurements are not all present in the current repository history. Do not invent missing evidence.

## Important research boundaries

Input features and labels remain externally supplied in the rule-learning milestones. These experiments do not demonstrate general Chinese understanding, causal discovery, or general intelligence. Keep one central cognitive core; learning and memory are internal capabilities, not peer agents. Do not load pretrained foundation models or call external LLM APIs in the core experiments.

## Next implementation task

**NCA-1.2 — Automatic Feature Discovery**

1. Rank candidate feature combinations from training examples.
2. Bound search using maximum feature count and candidate limits.
3. Prefer simpler sufficient combinations and reduce redundant supersets.
4. Keep a strict held-out test set untouched during discovery.
5. Compare against NCA-0.9 single-feature rules and NCA-1.1 bounded combinations.
6. Test noise and ambiguity; report coverage, accuracy, selective accuracy, rule count, runtime, and search size.
7. Document failure cases and avoid claims beyond the tested datasets.

## Required end-of-session routine

Append the actual question decomposition, hypotheses, decision rationale, files changed, commit, tests, measured evidence, failures/corrections, limitations, next question, and learning-story seed to `docs/DEVELOPMENT_LOG.md`. Update this file. Do not claim CI success until the workflow for the latest relevant commit has completed successfully.
