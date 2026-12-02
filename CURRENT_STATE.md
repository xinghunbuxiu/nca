# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0q-structured-attribute-evidence`  
**Base:** NCA-2.0p validated docs HEAD `f814fd3ef804770d54872437ec5e83af8212c35f`.  
**Current experiment:** NCA-2.0q structured attribute evidence boundary.  
**PR:** pending exact-head CI and artifact inspection.  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## Previous milestone: NCA-2.0p

Implementation HEAD `524157f00e29a85eb71ae76141bdbacdd11b011c` passed Push Run #46845447891 and PR Run #46845471424. Documentation/handoff HEAD `f814fd3ef804770d54872437ec5e83af8212c35f` passed Push Run #46846207063 and PR Run #46846215333. Artifact `15587570782` was parsed; all six assertions passed. On 64 held-out cases, the fixed density-gap rule still falsely split 14/32 pure cases (43.8%) and detected only 8/32 mixed cases (25.0%). A pure two-lobed bridge distribution was split in 7/8 cases. Conclusion: geometry alone cannot establish semantic identity. Production learner unchanged.

## NCA-2.0q question

Can independently observed structured attributes help compare candidate identity when geometry disagrees, while preserving UNKNOWN for missing, conflicting, or non-identifiable evidence?

## Implementation

- Pairwise geometry and structured-attribute channels are evaluated independently.
- Four fields: function, shape, material, usage; require at least three shared fields.
- Attribute status is SAME_CANDIDATE, DIFFERENT_CANDIDATE, UNKNOWN_INSUFFICIENT, or UNKNOWN_CONFLICT.
- Seven scenarios × eight seeds (101–108) = 56 datasets; 48 observations and 1,128 pairs per dataset.
- Includes one semantic group with two distant geometry modes, distinct groups with overlapping geometry, attribute collision, missing fields, conflicting profiles, and noisy attributes.
- Hidden labels post-hoc only; production `nca/concepts.py` unchanged.
- Added evaluator, seven tests, bilingual docs, CI step and artifact.

## Validation status

Implementation, protocol, and metric-aggregation regression test committed. Earlier runs failed because the evaluator tried to average an all-None accuracy metric; `_mean_metric` now skips undefined values and returns None when no value exists. New exact-head Push/PR CI runs are pending. Do not claim results until both complete and the JSON artifact is downloaded and parsed.

## Next step

Compare per-channel accuracy and coverage, with special attention to geometry/attribute disagreement and attribute-collision non-identifiability. SAME_CANDIDATE is only a proposal, never a final identity assertion.
