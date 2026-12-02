# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0m-multiview-cluster-integrity`  
**Base:** `c101d6f6dab1bed403186164bcf4de399decf254` (NCA-2.0l validated docs HEAD)  
**Current experiment:** NCA-2.0m multi-view cluster-integrity diagnostics.  
**PR:** to be opened after implementation commit.  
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

Implementation is being committed on a dedicated research branch. Do not claim results until exact-head Push and PR CI complete and the JSON artifact is inspected.
