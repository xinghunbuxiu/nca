# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Research phase:** CPU-first, no-foundation-model cognitive architecture experiments

## Current verified milestone

**NCA-1.1 — Bounded combination-rule learning**

- Code: `nca/combination.py`
- Tests: `tests/test_combination.py`
- Scope: `docs/NCA_11_COMBINATION.md`
- Latest verified commit: `31215ca27bbe2ca2c81daa46888f7e8fbcca7921`
- GitHub Actions: https://github.com/xinghunbuxiu/nca/actions/runs/46593509769
- Recorded result: constructed synthetic data accepted the A+B combination (support 3, precision 100%) while rejecting either individual feature at 75% precision under the 0.8 threshold.

## Important limitation

Input features and labels are supplied by the dataset. The experiment does not extract concepts from raw Chinese text, demonstrate general language understanding, or establish causal reasoning.

## Next task

Implement **NCA-1.2 — Automatic Feature Discovery**:
1. Automatically rank candidate feature combinations from training examples.
2. Bound search using maximum feature count and candidate limits.
3. Prefer simpler sufficient combinations and reduce redundant supersets.
4. Keep a strict held-out test set untouched during discovery.
5. Compare against NCA-0.9 single-feature rules and NCA-1.1 bounded combinations.
6. Test noisy and ambiguous examples; report coverage, accuracy, selective accuracy, and rule count.
7. Document failure cases and avoid claims beyond the tested dataset.

## Required workflow for every future session

Read `docs/DEVELOPMENT_MEMORY.md` and the latest entry in `docs/DEVELOPMENT_LOG.md` first. Verify the repository HEAD and the latest matching Actions run before continuing. After implementation, append the decomposition, decisions, tests, evidence, limitations, and next question to the log; update this checkpoint.

## Educational output direction

Every milestone should also produce a small learning-story seed:
- one question suitable for a beginner;
- one accurate child-friendly analogy;
- a sequence of visual scenes;
- one simple activity or question for the learner;
- the real technical result and its limitations.

Later, these story seeds can be assembled into illustrated lessons or animation scripts. The educational version must preserve the actual chronology and must not turn analogies into false technical claims.
