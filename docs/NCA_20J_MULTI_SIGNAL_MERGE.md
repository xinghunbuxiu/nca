# NCA-2.0j: multi-signal concept-merge diagnostics and abstention

## Research question

NCA-2.0i showed that one label-free geometric proximity signal can partly repair fragmentation, but can also worsen pairwise F1 when distinct generating groups overlap. This phase asks whether independent diagnostics can identify when a geometric merge proposal is better supported—and whether a conservative policy should abstain when evidence is incomplete.

## Predeclared signals

The evaluator first creates candidate pairs using the NCA-2.0i mutual-nearest geometry rule (normalized cross-gap threshold 1.5). It then measures three auxiliary signals without using synthetic labels:

1. **Local bridge support:** fraction of directed k-nearest-neighbor edges (k=3) crossing between the two candidate concepts; threshold 0.08.
2. **Resampling stability:** eight deterministic 80% subsamples are refit; original concepts are mapped to resampled concepts by member Jaccard overlap. A candidate is stable when it remains a mutual-nearest geometric proposal in at least 75% of resamples.
3. **Feature-space robustness:** the same candidate is re-evaluated after two predeclared anisotropic coordinate scalings, (0.5, 2.0) and (2.0, 0.5). It is robust when the geometric proposal survives both.

These are not assumed to be statistically independent. They are distinct diagnostics with different failure modes; correlation between them is itself relevant.

## Policies compared

- Geometry only.
- Geometry plus each auxiliary signal separately.
- Two-of-three auxiliary-signal consensus.
- All-three conservative policy; otherwise abstain.

Every policy is scored on the same fitted concepts and synthetic cases. Hidden generating labels are accessed only after proposals are fixed. No automatic merge is added to production `ConceptLearner`.

## Scenarios and measurements

Four NCA-2.0i scenarios are repeated over eight new deterministic seeds: elongated single concept, nearby distinct concepts, overlapping distinct concepts, and well-separated negative control. Report proposal count, pair precision/recall/F1, false-positive pairs, and per-candidate signal diagnostics. A lower proposal count is not automatically better: it may reduce false merges while preserving fragmentation.

## Limitations

- This is a small synthetic mechanism study, not semantic concept identity or held-out generalization.
- The three auxiliary signals are not proven independent and may agree on the same wrong answer.
- Resampling stability measures stability under this specific sampling protocol, not truth.
- Anisotropic scaling is a stress test, not a learned feature relevance model.
- No result from this experiment alone authorizes production auto-merge.

## Child-friendly learning-story seed

A child has three clues before joining two pieces of a map: do roads connect across the border, does the match survive when some houses are hidden, and does it still look close when the map is stretched in different directions? If the clues disagree, the child can leave the pieces separate and write “not sure yet.” This is a teaching analogy, not a literal description of NCA internals.

## Reproduce

`python -m unittest tests.test_multi_signal_merge -v`

`python -m experiments.evaluate_multi_signal_merge`
