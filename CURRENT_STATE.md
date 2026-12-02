# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0p-heldout-gap-validation`  
**PR:** #28 https://github.com/xinghunbuxiu/nca/pull/28 (open, unmerged).  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## NCA-2.0o result

NCA-2.0o's fixed density-gap filter reduced pure false splits from 10/24 to 6/24 on new synthetic seeds while retaining 16/40 mixed detections. This was encouraging but incomplete: six skewed-pure false splits remained, and the test was not an independent held-out evaluation.

## NCA-2.0p held-out result

Implementation HEAD `524157f00e29a85eb71ae76141bdbacdd11b011c` passed PR Run #46845471424. Artifact `15587570782` was downloaded and parsed; all six evaluator assertions passed. Push Run #46845447891 was still running when this handoff was prepared.

- 64 cases on new seeds 91–98: 32 pure and 32 mixed.
- Baseline: 21/32 pure false splits (65.6%), 8/32 mixed detections (25.0%).
- Gap corroboration: 14/32 pure false splits (43.8%), 8/32 mixed detections (25.0%).
- The filter removed seven false alerts but added no detections.
- Pure curved arc 7/8 baseline false splits, 2/8 after filter; pure ring 0/8; pure skewed 6/8 baseline, 5/8 after; pure two-lobed bridge (one semantic group) 8/8 baseline, 7/8 after.
- Only clearly separated mixed data detected (8/8); partial overlap, irrelevant dimensions, scale imbalance each 0/8.

## Conclusion

The fixed two-means/silhouette plus projection-gap rule is not a reliable general cluster-integrity diagnostic. A geometrically multimodal cluster may still represent one semantic group. No production `nca/concepts.py` change and no automatic split/merge.

## Next research step

NCA-2.0q should stop treating geometric cluster splitting as semantic concept discovery. Investigate what additional independent evidence is needed to distinguish geometric modes from semantic categories, using explicitly supplied context/attributes or prediction consistency, while retaining UNKNOWN when evidence is absent. Keep the current geometric diagnostic evaluator-only.
