# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0m-multiview-cluster-integrity`  
**Base:** `c101d6f6dab1bed403186164bcf4de399decf254` (NCA-2.0l validated docs HEAD)  
**Current experiment:** NCA-2.0m multi-view cluster-integrity diagnostics.  
**PR:** #25 https://github.com/xinghunbuxiu/nca/pull/25 (open, unmerged).  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## Previous milestone: NCA-2.0l

NCA-2.0l completed 1,792 synthetic fits. Exact implementation HEAD `798c9a7aafdcbe0be17c59b7ba71a5e7d2c790f9` passed Push Run #46824936704 and PR Run #46824952910. Docs/handoff HEAD `c101d6f6dab1bed403186164bcf4de399decf254` passed Push Run #46836681242 and PR Run #46836684757. Candidate discovery remained sensitive to threshold/noise; mean unassigned observations rose from 0.04 to 21.57 out of 48 as noise sigma rose from .004 to .20. Production learner remained unchanged.

## NCA-2.0m question

Can a second observation view diagnose a cluster's internal multimodality while explicitly separating (a) a detectable split signal, (b) insufficient support, and (c) missing view data—without asserting that no detected split means the cluster is pure?

## Implementation plan

- Label-free primary-view concept formation using existing ConceptLearner.
- Secondary-view two-means/silhouette diagnostic only, joined by observation ID.
- Five scenarios × eight seeds, including pure unimodal, secondary-separated mixture, non-identifiable overlap, low support, and missing view.
- Hidden labels used only after decisions for evaluator scoring.
- Production `nca/concepts.py` unchanged; no automatic split/merge.

## Validation status

Exact implementation HEAD `efe6b677929914698705b532b60920f8057feffd` passed Push Run #46839292279 and PR Run #46839317646. Artifact `15584536158` was parsed: 40 cases; status counts 16 NO_SPLIT_SIGNAL_NOT_PROOF, 8 MULTIMODAL_SPLIT_SIGNAL, 8 INSUFFICIENT_SUPPORT, 8 UNRESOLVED_MISSING_VIEW. All 6 evaluator assertions passed. Split-signal recall was 0.25 over 32 evaluator-labeled mixed clusters; zero false split signals among 8 pure synthetic cases. These results are not production calibration and do not justify automatic split/merge. Production learner unchanged.

## Next research step

NCA-2.0n should test whether this diagnostic's threshold and two-means assumption survive controlled secondary-view geometry changes: elongated unimodal distributions, skewed distributions, unequal-density mixtures, partial overlap gradients, feature scaling, and added irrelevant dimensions. Freeze thresholds before held-out seeds; report false-split rate, mixed-cluster detection, abstention, and coverage separately. Do not tune with hidden labels or change production behavior.
