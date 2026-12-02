# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0o-density-aware-split-abstention`  
**Base:** NCA-2.0n documentation/results HEAD `40ea8ce474561e7e8afb01c1b9fd6344d85d0a9b`.  
**Current experiment:** NCA-2.0o density-gap corroboration and split abstention.  
**PR:** pending exact-head CI and artifact inspection.  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## Previous milestone: NCA-2.0n

Exact implementation HEAD `b5d9b89a60c3389ecaedf3a5346c797b43a64040` passed Push Run #46841534631 and PR Run #46841546441. Documentation/handoff HEAD `40ea8ce474561e7e8afb01c1b9fd6344d85d0a9b` passed Push Run #46842425766 and PR Run #46842433884. Artifact `15584112638` was parsed; all six assertions passed. At threshold 0.55, pure false split was 10/24 (41.7%) and mixed detection was 16/40 (40.0%). Elongated pure 4/8 and skewed pure 6/8 false splits; clear mixture and unequal density 8/8 detected; partial overlap, irrelevant dimensions, and scale imbalance 0/8 detected. The initial reversed monotonicity assertion failure and correction are recorded in DEVELOPMENT_LOG. Production learner unchanged.

## NCA-2.0o question

Can a simple projection-gap corroboration reduce false split alerts from two-means/silhouette while retaining useful detection, with explicit abstention when geometric evidence is weak?

## Implementation

- Compare NCA-2.0n baseline silhouette ≥ 0.55 with a corroboration rule requiring projection-gap ratio ≥ 5.0.
- Projection gap is measured along the centroid axis and normalized by median within-cluster adjacent spacing.
- Reuse eight scenario families but use new deterministic seeds 71–78 (64 cases).
- Statuses: SPLIT_SIGNAL_CORROBORATED, WEAK_GAP_ABSTAIN, NO_SPLIT_SIGNAL_NOT_PROOF.
- Hidden labels post-hoc only; production `nca/concepts.py` unchanged.
- Added evaluator, six focused tests, bilingual docs, CI step and artifact.

## Validation status

Implementation and protocol are committed on the dedicated branch. Do not claim results until exact-head Push and PR CI complete and the JSON artifact is downloaded and parsed.

## Next step

Evaluate whether the density-gap rule reduces false splits without destroying detection. Treat it as a heuristic, not a general density estimator. No production integration or automatic split/merge.
