# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0p-heldout-gap-validation`  
**Base:** NCA-2.0o result/handoff HEAD `5d347a36d9e7b2bb1061606f9466028a8c1f2932`.  
**Current experiment:** NCA-2.0p held-out validation of density-gap corroboration.  
**PR:** pending exact-head CI and artifact inspection.  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## Previous milestone: NCA-2.0o

Exact implementation HEAD `8cb60adf88b9d7098bbba5dd233508a4f2e559a0` passed Push Run #46843564285 and PR Run #46843586556. Documentation/handoff HEAD `5d347a36d9e7b2bb1061606f9466028a8c1f2932` passed Push Run #46844463645 and PR Run #46844471533. Artifact `15585777877` was parsed; all five assertions passed. With frozen thresholds (silhouette 0.55, projection-gap ratio 5.0), pure false splits fell from 10/24 to 6/24 while mixed detections remained 16/40. Six skewed-pure false splits remained. No production learner change.

## NCA-2.0p question

Does the fixed NCA-2.0o density-gap rule generalize to untouched seeds and pure curved, ring-shaped, and multi-lobed distributions?

## Implementation

- Frozen thresholds from NCA-2.0o: silhouette 0.55 and gap ratio 5.0.
- New seeds 91–98, eight scenarios × eight seeds = 64 cases.
- Pure controls: curved arc, ring, two-lobed distribution connected by a bridge, skewed distribution.
- Mixed controls: clear separation, partial overlap, irrelevant dimensions, scale imbalance.
- Hidden labels post-hoc only; production `nca/concepts.py` unchanged.
- Added evaluator, six tests, bilingual docs, CI step and artifact.

## Validation status

Implementation and protocol committed. Do not claim results until exact-head Push and PR CI complete and the JSON artifact is downloaded and parsed.

## Next step

Compare baseline and corroborated false splits/detections per scenario. Do not change the 0.55/5.0 thresholds in this held-out stage.
