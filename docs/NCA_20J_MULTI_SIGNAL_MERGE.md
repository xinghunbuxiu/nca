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


## Measured results — validated

Exact tested branch HEAD: `34ce9a523113aff33cf790237ae6c89e0b05f348`. Push Run #46811311934 and PR Run #46811318139 both succeeded. Full repository suite: 275/275 tests; dedicated NCA-2.0j suite: 4/4 tests; evaluator assertions: 5/5. Final JSON artifact: `nca-2-0j-multi-signal-merge-abstention-results`, ID `15570528019`.

### Main results

Mean pairwise F1 and total false-positive pairs across eight seeds:

| Scenario | Baseline F1 / FP | Geometry only F1 / FP | Bridge F1 / FP | Stability F1 / FP | Feature robustness F1 / FP | Two-of-three F1 / FP | All-three F1 / FP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Elongated single concept | 0.363 / 0 | 0.531 / 0 | 0.380 / 0 | 0.363 / 0 | 0.484 / 0 | 0.363 / 0 | 0.363 / 0 |
| Nearby distinct concepts | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 |
| Overlapping distinct concepts | 0.850 / 782 | 0.778 / 2,534 | 0.850 / 782 | 0.844 / 1,142 | 0.838 / 1,502 | 0.844 / 1,142 | 0.850 / 782 |
| Well-separated distinct concepts | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 | 1.000 / 0 |

FP counts are totals across the eight seeds, not per-seed rates. In the overlapping scenario, geometry-only adds 1,752 false-positive pairs over the baseline. Stability-only adds 360; feature-robustness-only adds 720; two-of-three consensus adds 360. The all-three conservative policy adds none—but it also makes no repair proposals in the elongated scenario.

### Candidate signal support

- Elongated scenario: 10 geometric candidate pairs; bridge passed 1/10, resampling stability 0/10, feature robustness 7/10.
- Overlapping scenario: 4 geometric candidate pairs; bridge passed 0/4, resampling stability 1/4, feature robustness 2/4.
- Nearby and well-separated controls produced no geometric candidates.

### Interpretation

1. Geometry-only is the most useful repair signal for elongated fragmentation in this finite synthetic test (F1 0.363→0.531), but it harms overlapping distinct concepts (0.850→0.778).
2. Bridge and stability filters reject nearly all useful elongated candidates. Feature robustness retains some repairs but still allows false merges in overlap.
3. Two-of-three consensus does not resolve the trade-off: it leaves elongated fragmentation unrepaired and still lowers overlap F1 to 0.844.
4. All-three conservative abstention avoids additional false merges, but does not improve the baseline partition. This is a safety/coverage trade-off, not a successful merge learner.
5. No auxiliary signal is demonstrated to be independent, truthful, or sufficient for semantic identity. Agreement among signals is not proof.

### Decision

Do not add automatic concept merging to production `ConceptLearner`. Keep candidate pairs as diagnostics only. Where evidence conflicts or fails the conservative gate, retain the existing partition and expose an unresolved/abstain state rather than force a merge. Future work should seek genuinely new evidence, not tune these thresholds against hidden labels.
