# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0n-secondary-view-geometry-stress`  
**Current experiment:** NCA-2.0n secondary-view geometry stress.  
**PR:** #26 https://github.com/xinghunbuxiu/nca/pull/26 (open, unmerged).  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## Previous milestone: NCA-2.0m

Implementation HEAD `efe6b677929914698705b532b60920f8057feffd` passed Push Run #46839292279 and PR Run #46839317646. The docs/handoff HEAD `2ff1854699340b0454284410fba618d8cf0d9e88` also passed Push Run #46840145113 and PR Run #46840156581. Artifact `15584536158` was parsed; all six assertions passed. Across 40 cases, 8/8 primary-overlap/secondary-separated mixtures showed a split signal, 0/8 secondary-overlapping mixtures did, and the diagnostic abstained for all low-support and missing-view cases. Aggregate split-signal recall was 8/32 = 0.25. Production learner unchanged.

## NCA-2.0n results

Exact implementation HEAD `b5d9b89a60c3389ecaedf3a5346c797b43a64040` passed Push Run #46841534631 and PR Run #46841546441. PR artifact `15584112638` was downloaded and parsed; all six evaluator assertions passed.

- 64 cases: 24 pure and 40 mixed.
- Frozen threshold 0.55: 10/24 pure cases falsely split (41.7%); 16/40 mixed cases detected (40.0%).
- Pure elongated: 4/8 false splits; pure skewed: 6/8 false splits.
- Clear separated mixture: 8/8 detected; unequal-density mixture: 8/8 detected.
- Partial overlap, irrelevant dimensions, and scale imbalance: each 0/8 detected.
- A threshold sweep shows 0.75 had zero false splits in this sample while retaining 16/40 detections, but this is post-hoc on the same synthetic cases and is not a validated production threshold.
- The experiment supplies each full dataset as one hypothetical cluster, isolating the secondary diagnostic; it does not test upstream ConceptLearner partitioning.

## Failure and correction

The first NCA-2.0n run at `5dc67591807c639f3511fcebdb06a9ef1b008a49` failed because the threshold monotonicity assertion was reversed. The seven focused unit tests passed and the evaluator produced all 64 metrics, but the assertion incorrectly required a positive result at a lower threshold to imply a positive result at a higher threshold. Corrected it so a positive result at the higher threshold must also be positive at the lower threshold. The corrected exact HEAD above passed both CI workflows and produced the inspected artifact. The original failure remains in DEVELOPMENT_LOG.

## Current interpretation

The fixed two-means/silhouette diagnostic is not a safe general cluster-integrity test. It over-splits some elongated/skewed pure distributions and misses partial-overlap, nuisance-dimension, and scale-imbalance mixtures. No production `nca/concepts.py` change; no automatic split/merge.

## Next research step

NCA-2.0o should compare alternative label-free diagnostics under the same frozen scenario suite: robustly standardized geometry, density-aware cluster validity, and a conservative multi-signal abstention rule. Use a development seed set for design and a separate held-out seed set for evaluation. Keep hidden labels out of fitting and threshold selection. Do not select the 0.75 threshold from NCA-2.0n for production.
