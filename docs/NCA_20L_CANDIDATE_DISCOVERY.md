# NCA-2.0l — Candidate discovery diagnostics

## Question

Why does the primary-view ConceptLearner fail to produce candidate pairs that expose the second-view separation control? Before adding more evidence signals, measure how candidate discovery depends on learner partitioning.

## Protocol

- 8 deterministic seeds.
- Two hidden groups, 24 observations each, in a 2D numeric space.
- Seven center separations: 0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.8.
- Four isotropic noise levels: 0.004, 0.02, 0.08, 0.2.
- Eight complete-link learner distance thresholds: 0.015, 0.03, 0.06, 0.12, 0.25, 0.5, 1.0, 2.5.
- For each fit, run the existing label-free mutual-nearest merge proposal at a fixed gap ratio threshold of 5.0.
- Report concept count, assigned/unassigned observations, weighted concept purity, mixed concepts, candidate count, same-hidden-label vs cross-hidden-label candidate counts, and pairwise metrics before/after candidate merges.
- Hidden labels are used only after fitting and proposal generation for diagnostics/scoring. They never enter learner inputs or proposal generation.
- Production ConceptLearner is unchanged.

This is a 1,792-fit factorial diagnostic. It is not a held-out generalization benchmark and does not prove that the synthetic labels correspond to real-world semantic concepts.

## Why this experiment

NCA-2.0k showed that a dataset may contain a separated second view while learner-generated primary-view candidates fail to expose that separation. A downstream evidence classifier cannot compensate for a candidate discovery stage that does not produce the relevant pair. This experiment isolates the upstream partition/candidate stage.

## Interpretation discipline

- High concept purity with zero candidates means the learner partitions the data but the merge proposal rule does not connect the relevant fragments.
- Low purity or mixed concepts means the learner has already combined distinct hidden groups; a later concept-level merge cannot undo that.
- More candidates are not automatically better: cross-hidden-label candidates are false merge opportunities, measured only post hoc.
- Thresholds are swept as diagnostics, not selected on a hidden test set. Do not promote a threshold to production from this experiment alone.
- Identical observable distributions at separation 0 are a non-identifiability control, not a recoverable clustering target.

## Limits and next step

No production changes. If candidate discovery is unstable, investigate a principled alternative proposal mechanism or explicit UNKNOWN/abstention at the cluster level. Any future method must be compared on held-out seeds and adversarial overlap controls before a production change is considered.
