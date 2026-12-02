# NCA-2.0i: label-free diagnostics for fragmented concept merges

## Question

NCA-2.0h found that noise can change the discovered concept partition. A possible response is to merge concepts that were split accidentally. But nearby concepts may be genuinely distinct. This phase tests a bounded, label-free merge proposal before changing production learning.

## Proposal rule (evaluator-only)

For each pair of learned concepts, calculate the minimum distance between their members and each concept's median within-concept nearest-neighbor spacing. Divide the cross-concept gap by the larger within-concept spacing. Propose a merge only when the concepts are mutual nearest neighbors and this ratio is below a predeclared threshold.

The primary threshold is 1.5; a sweep over 0.75, 1.0, 1.5, 2.0, and 3.0 exposes sensitivity. The proposal function receives only fitted concepts and numeric observations, never synthetic group labels.

This is a geometric heuristic, not a semantic relation learner. It may confuse adjacent fragments with overlapping but distinct concepts.

## Synthetic scenarios

Eight deterministic seeds per scenario:
- **Elongated single concept:** one continuous elongated source distribution that complete-link diameter constraints may fragment.
- **Nearby distinct concepts:** two compact, close but separated groups; tests false merges.
- **Overlapping distinct concepts:** two distinct generating groups with overlapping measurements; intentionally difficult.
- **Well-separated distinct concepts:** negative control.

Ground-truth labels are stored separately and used only after proposals are fixed to score pairwise precision, recall, and F1. Unassigned observations remain singleton items and cannot be merged. This is in-sample mechanism evaluation, not held-out generalization.

## Interpretation boundaries

- A successful merge on an elongated synthetic group does not mean the system inferred a real-world concept.
- A false merge between overlapping groups is a substantive failure.
- Report the full threshold sweep; do not select the primary threshold after inspecting hidden-label scores.
- No production `ConceptLearner` change is authorized by this experiment.
- No claim about semantics, causal reasoning, or general intelligence follows.

## Learning-story seed

Imagine one long village split into several map pieces because a ruler has a maximum drawing length. The nearest edges of two pieces almost touch, compared with the usual spacing between houses inside each piece. But two different villages can also sit close together. Ask: “How can we decide whether to join the map pieces without already knowing which village each house belongs to?” This is an analogy for a geometric test, not a literal account of NCA internals.

## Reproduce

`python -m unittest tests.test_label_free_merge -v`

`python -m experiments.evaluate_label_free_merge`


## Measured results — validated

Exact implementation HEAD: `f4a4a81d6930392b28024647acab8492eca75ec5`. Push Run #424 and PR Run #425 both succeeded. The full repository suite passed 271/271 tests; the dedicated NCA-2.0i suite passed 4/4 tests; all seven evaluator assertions passed. The final JSON artifact is valid and was uploaded as `nca-2-0i-label-free-merge-diagnostics-results`, ID `15570081023`.

### Primary threshold = 1.5

| Scenario (8 seeds) | Baseline concepts (mean) | Proposed merges (mean) | Baseline pair F1 | Merged pair F1 | Merged precision | Recall before → after | False-positive pairs after merge |
|---|---:|---:|---:|---:|---:|---:|---:|
| Elongated single source concept | 4.625 | 1.500 | 0.351 | 0.513 | 1.000 | 0.214 → 0.349 | 0 |
| Nearby distinct concepts | 2.000 | 0 | 1.000 | 1.000 | 1.000 | 1.000 → 1.000 | 0 |
| Overlapping distinct concepts | 2.000 | 0.125 | 0.934 | 0.911 | 0.888 | 0.937 → 0.956 | 792 |
| Well-separated distinct concepts | 2.000 | 0 | 1.000 | 1.000 | 1.000 | 1.000 → 1.000 | 0 |

### Threshold sensitivity on overlapping distinct groups

| Threshold | Mean proposed merges | Pair F1 | Pair precision | Pair recall | False-positive pairs |
|---:|---:|---:|---:|---:|---:|
| 0.75 | 0 | 0.934 | 0.932 | 0.937 | 306 |
| 1.00 | 0 | 0.934 | 0.932 | 0.937 | 306 |
| 1.50 | 0.125 | 0.911 | 0.888 | 0.956 | 792 |
| 2.00 | 0.250 | 0.874 | 0.830 | 0.962 | 1,344 |
| 3.00 | 0.625 | 0.775 | 0.670 | 0.990 | 2,928 |

The 306 false-positive pairs at thresholds 0.75 and 1.00 already exist in the baseline partition because the overlapping distributions are difficult to separate. At threshold 1.5 and above, merge proposals add further false-positive pairs.

### Interpretation

1. The heuristic partially repairs fragmentation in the elongated one-source scenario: mean pair recall rises from 0.214 to 0.349 and F1 from 0.351 to 0.513, with no added false-positive pairs in these eight seeds.
2. It correctly abstains on the compact nearby-distinct and well-separated controls at the primary threshold.
3. It fails on overlapping distinct concepts. As the threshold increases, recall rises but precision and F1 fall sharply. The primary threshold 1.5 already lowers F1 from 0.934 to 0.911.
4. Therefore, this single geometric signal cannot reliably distinguish “adjacent fragments of one concept” from “two distinct concepts whose measurements overlap.”
5. This is in-sample synthetic evidence only. It does not demonstrate held-out generalization, semantic identity, or a production-ready merge rule.

### Preserved output-format defect

The first NCA-2.0i CI run (Push Run #416, implementation HEAD `c8203fc99315c88ea634bce34f4583a228b7325b`) passed 271 tests and the initial six evaluator assertions, but the result writer emitted a literal backslash-n suffix, making the JSON artifact invalid to strict parsers. The raw artifact (ID `15569532287`) is retained as a failed output-format attempt, not as the final artifact. The writer was corrected to emit a real newline, and an explicit assertion was added to preserve the overlapping-group false-merge tradeoff. Final Push Run #424 and PR Run #425 passed on HEAD `f4a4a81d6930392b28024647acab8492eca75ec5`; the final artifact parses as valid JSON.
