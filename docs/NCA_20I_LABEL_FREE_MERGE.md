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
