# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0o-density-aware-split-abstention`  
**PR:** #27 https://github.com/xinghunbuxiu/nca/pull/27 (open, unmerged).  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## NCA-2.0n result

Documentation/handoff HEAD `40ea8ce474561e7e8afb01c1b9fd6344d85d0a9b` passed Push Run #46842425766 and PR Run #46842433884. At fixed threshold 0.55, raw two-means/silhouette produced 10/24 pure false splits (41.7%) and 16/40 mixed detections (40.0%). It falsely split elongated and skewed pure distributions and missed partial-overlap, nuisance-dimension, and scale-imbalance mixtures. The initial reversed monotonicity assertion failure and correction are recorded in DEVELOPMENT_LOG.

## NCA-2.0o result

Exact implementation HEAD `8cb60adf88b9d7098bbba5dd233508a4f2e559a0` passed Push Run #46843564285 and PR Run #46843586556. Artifact `15585777877` was downloaded and parsed; all five evaluator assertions passed.

- 64 cases, new seeds 71–78.
- Baseline at silhouette 0.55: pure false split 10/24 (41.7%), mixed detection 16/40 (40.0%).
- With centroid-axis projection-gap ratio ≥ 5.0: pure false split 6/24 (25.0%), mixed detection 16/40 (40.0%).
- Four false split alerts were filtered without losing the 16 baseline detections in this sample.
- Pure elongated false split: 3/8 → 0/8; pure skewed: 7/8 → 6/8.
- Clear and unequal-density mixtures: 8/8 retained. Partial-overlap, irrelevant-dimension, and scale-imbalance mixtures remain 0/8 detected.
- The method remains evaluator-only. It is a one-dimensional heuristic, not a general density estimator.

## Current interpretation

The projection-gap signal is a useful corroborating feature in some cases, but it does not solve skewed distributions or mixtures hidden by overlap/nuisance/scale. No production `nca/concepts.py` change and no automatic split/merge.

## Next research step

NCA-2.0p should validate the filter on a separate, untouched seed set and add curved/non-convex and multi-lobed pure controls. Compare false split, detection, and abstention separately. Do not adjust the fixed 0.55/5.0 thresholds based on the current artifact.
