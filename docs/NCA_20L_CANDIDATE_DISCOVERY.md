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


## Measured results — exact HEAD 798c9a7

- Push Run #46824936704 and PR Run #46824952910 both succeeded on exact HEAD `798c9a7aafdcbe0be17c59b7ba71a5e7d2c790f9`; full repository test suite and the 1,792-fit evaluator completed. Artifact: `nca-2-0l-candidate-discovery-results`, ID `15577685592`; valid JSON; all 7 evaluator assertions passed.
- Full factorial: 8 seeds × 7 separations × 4 noise levels × 8 learner thresholds = 1,792 fits. Candidate proposals remained label-free; hidden labels were used only after proposals for diagnostics/scoring. Production `nca/concepts.py` unchanged.
- Across all fits: mean 0.632 candidates/fit; 674 cross-hidden-label candidate pairs appeared across 475 fits; 678 fits produced at least one candidate. This is a warning that candidate generation can create false-merge opportunities, not evidence that those proposals are safe.
- Mean unassigned observations per fit rose with noise: 0.04 at sigma 0.004, 3.73 at 0.02, 13.80 at 0.08, and 21.57 at 0.20 (48 observations per fit). Mean discovered concept count was 1.66, 3.30, 3.29, and 3.01 respectively. Noise therefore creates both fragmentation and loss of coverage; concept count alone hides this.
- At identical centers (separation 0), every generated candidate across the four noise levels was cross-hidden-label (8, 33, 49, 48 respectively). This is the intended non-identifiability boundary: labels cannot be recovered from identical observable distributions. Do not interpret these as algorithmically knowable mistakes.
- Averaged over fits with defined pair F1, post-candidate-merge F1 was higher than baseline by +0.020, +0.045, +0.043, and +0.052 at the four increasing noise levels. This average is not a held-out score and masks severe per-condition false merges; it must not be used to justify automatic merging.
- Some clean, clearly separated conditions produced useful same-label fragment candidates; other threshold/noise combinations collapsed both groups into one mixed concept, or left many observations unassigned. A threshold that works in one cell is not a universal operating point.

## Conclusion and next step

NCA-2.0l locates the upstream bottleneck more clearly: candidate availability depends strongly on the partition threshold and noise, while mixed clusters and unassigned observations are separate failure modes. A downstream evidence classifier cannot fix missing candidate pairs; nor can it safely repair a mixed concept after distinct groups have already been combined. The next experiment should separate three outcomes explicitly—fragmented-but-pure, mixed/irrecoverable, and insufficiently assigned—and test a conservative cluster-level UNKNOWN/abstention rule on held-out seeds and adversarial overlap. Do not change production ConceptLearner or enable automatic merges.
