# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Current research branch:** `research/nca-2-0j-multi-signal-merge-abstention`  
**Base HEAD:** `0fbcc4014cdd25ec06c2dbd0cda2b9c4cff1ab7a` (NCA-2.0i docs/handoff; Push Run #428 and PR Run #429 succeeded).  
**Previous research PR:** [PR #21](https://github.com/xinghunbuxiu/nca/pull/21) — open, unmerged.  
**Current phase:** NCA-2.0j multi-signal merge diagnostics; implementation and exact-HEAD CI pending.  
**PR policy:** Keep all PRs open and unmerged unless the user explicitly asks to merge.

## Active research — NCA-2.0j

- Question: can multiple diagnostics improve on the single geometric merge proposal from NCA-2.0i, and should the system abstain when evidence is incomplete?
- Compare local kNN bridge support, resampling stability, and anisotropic feature-space stress robustness.
- Compare each auxiliary signal alone, two-of-three consensus, and all-three conservative abstention against geometry-only.
- Four synthetic scenarios × eight deterministic seeds. Hidden labels are only used after proposals are fixed for pairwise scoring.
- Production `nca/concepts.py` remains unchanged.
- Do not equate signal agreement with truth or statistical independence. Do not auto-merge in production.
- Latest validated prior phase: NCA-2.0i implementation HEAD `f4a4a81d6930392b28024647acab8492eca75ec5`, 271 tests, 4 dedicated tests, 7 evaluator assertions; final artifact ID `15570081023`.
- NCA-2.0i documentation/handoff HEAD `0fbcc4014cdd25ec06c2dbd0cda2b9c4cff1ab7a`; Push Run #428 and PR Run #429 succeeded. PR #21 remains open/unmerged.
- Historical note: an earlier CURRENT_STATE version incorrectly named 47ac as current HEAD; 0fbcc is the verified branch HEAD.

## Required continuation protocol

1. Read this handoff and the latest NCA-2.0j development-log entry.
2. Inspect the exact branch HEAD and matching Actions runs.
3. Preserve all previous negative results and failure records.
4. Update bilingual docs, README, development memory/log, and current state with measured results only after CI.
5. Keep PRs open/unmerged.
