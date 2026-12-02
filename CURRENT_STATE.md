# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0n-secondary-view-geometry-stress`  
**Base:** `2ff1854699340b0454284410fba618d8cf0d9e88` (NCA-2.0m docs and result record)  
**Current experiment:** NCA-2.0n secondary-view geometry stress.  
**PR:** pending implementation CI and artifact inspection.  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## Previous milestone: NCA-2.0m

Implementation HEAD `efe6b677929914698705b532b60920f8057feffd` passed Push Run #46839292279 and PR Run #46839317646. Artifact `15584536158` was downloaded and parsed; all six evaluator assertions passed. Forty cases produced 16 NO_SPLIT_SIGNAL_NOT_PROOF, 8 MULTIMODAL_SPLIT_SIGNAL, 8 INSUFFICIENT_SUPPORT, and 8 UNRESOLVED_MISSING_VIEW. The diagnostic detected 8/8 primary-overlap/secondary-separated mixtures, 0/8 secondary-overlapping mixtures, and 0/8 false split signals among eight pure synthetic cases. Aggregate mixed-cluster split-signal recall was 8/32 = 0.25 because the denominator also includes low-support and missing-view abstentions. No production learner change.

The subsequent docs/handoff HEAD `2ff1854699340b0454284410fba618d8cf0d9e88` is undergoing exact-head Push Run #46840156581 and PR Run #46840145113; both were still in progress at handoff. The implementation SHA above is independently validated.

## NCA-2.0n question

Does the fixed two-means/silhouette secondary-view diagnostic remain useful under elongated and skewed pure distributions, unequal-density mixtures, partial overlap, irrelevant dimensions, and feature-scale imbalance?

## Implementation

- Reuses NCA-2.0m's deterministic farthest-pair two-means and silhouette diagnostic.
- Isolates the secondary-view diagnostic by treating all 48 observations in each case as one hypothetical primary cluster.
- Eight scenarios × eight seeds = 64 cases.
- Fixed decision threshold 0.55; threshold sweep 0.35–0.75 is sensitivity reporting only.
- Hidden labels are post-hoc scoring only; production `nca/concepts.py` unchanged.
- Added evaluator, seven protocol tests, bilingual docs, CI step, and artifact upload.

## Validation status

Implementation is committed on the dedicated branch. Do not claim detection results until exact-head Push and PR CI complete and the JSON artifact is downloaded and parsed. Preserve per-scenario false split and detection rates; do not select a threshold using hidden labels.

## Next step

Inspect exact-head CI and artifact. If results show false splits on elongated/skewed pure data or missed mixed groups under nuisance dimensions/scale imbalance, keep the method evaluator-only and use the failure to define the next candidate diagnostic. No automatic split/merge.
