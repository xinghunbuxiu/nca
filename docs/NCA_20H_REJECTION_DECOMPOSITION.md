# NCA-2.0h: separating concept formation from rejection calibration

## Research question

NCA-2.0g showed that noisy training both increased the number of discovered concepts and destabilized some rejection outcomes. That observation does not tell us whether errors are caused by changing concept structure, changing calibration thresholds, or their interaction.

## Controlled decomposition

For each of six base seeds and two training-noise levels (sigma 0.35 and 0.70), build one unlabeled training pool and draw eight unstratified 80% subsamples. Compare three evaluator-only modes on the same held-out observations:

1. **Refit concepts + recalibrate:** refit the concept learner and all rejection thresholds from each subsample.
2. **Freeze reference concepts + recalibrate:** fit a reference concept structure once on a deterministic 80% reference subsample; assign each replicate to those frozen prototypes, then recalibrate local density and prototype-margin thresholds from that subsample.
3. **Refit concepts + freeze calibration:** refit concepts on each subsample, but reuse global density and margin thresholds calibrated once from the 80% reference subsample.

The frozen reference model is an experimental control, not a proposed production architecture. It uses the same 80% training budget as every refit replicate; the reference sample is replicate 0 for each seed. The global density threshold in mode 3 is the median of the reference model's supported per-concept density thresholds; this is an explicit scalar ablation, not a replacement for the per-concept estimator.

## Measurements

- Concept count and pairwise partition Jaccard against the reference partition.
- Mean nearest-reference prototype drift (a geometric diagnostic, not semantic identity).
- Known coverage, OOD acceptance/rejection, and selective accuracy for local-density and prototype-margin policies.
- Four held-out geometries remain separate: directional OOD, radial OOD, dense novel cluster, and ambiguous near-boundary known samples.

Hidden group IDs are used only after fitting to score predictions and map discovered clusters to synthetic groups. They do not enter fitting, calibration, or threshold selection. Calibration support below six members remains explicit rejection; no fallback threshold is invented.

## Interpretation rules

- If freezing concepts improves stability while recalibration still varies, structure changes contribute to instability.
- If freezing calibration changes outcomes while concepts are refit, calibration drift contributes.
- If only the fully refit/recalibrated mode degrades, the interaction may matter.
- These patterns are diagnostics, not causal proof: the ablations alter more than one geometric detail and are evaluated on finite synthetic data.
- Do not promote the best mode to production based on this benchmark.

## Limitations

Two-dimensional synthetic data, six seeds, eight overlapping subsamples per seed, and four hand-designed geometries do not establish real-world concept stability or OOD guarantees. Pairwise partition Jaccard and prototype drift are structural proxies, not semantic identity. No production ConceptLearner code is changed.

## Learning-story seed

A child first draws a village map from a whole tray of stones. Then the child repeatedly hides some stones. In one game, the child redraws both the village borders and the warning signs. In another, the village borders stay fixed but the warning signs are recalculated. In a third, the borders change while the old warning signs remain. Ask: “Which change made the visitor's answer move?” This story is an analogy for controlled experiments, not a literal description of NCA internals.

## Reproduce

Run `python -m unittest tests.test_rejection_decomposition -v` and `python -m experiments.evaluate_rejection_decomposition`.


## Method correction before final interpretation

The first implementation fitted the frozen reference model on the full 100% training pool while each refit used only 80%. Although the initial implementation passed CI (267 tests; evaluator 5/5), this gave the frozen controls extra training information. The initial artifact (ID 15567933585) is retained as a preliminary run, not the final fair comparison.

The evaluator was corrected so the frozen reference structure and its calibration are fitted from a deterministic 80% sample. This is the same sample size as every resample and is also replicate 0. Final interpretation must use the corrected exact-HEAD run only.


## Corrected equal-budget results — validated

Exact tested HEAD: `71d24d1426d3999cd44b415d60b1580ccf16cdd5`. Push Run #412 and PR Run #413 both succeeded. The full repository suite passed 267/267 tests; all five NCA-2.0h evaluator assertions passed. Artifact: `nca-2-0h-concept-calibration-decomposition-results`, ID `15568217512`.

### Structural stability

| Training noise | Mean concept count (range) | Partition Jaccard vs. 80% reference | Mean nearest-reference prototype drift |
|---|---:|---:|---:|
| Clean, sigma 0.35 | 3.00 (3–3) | 1.000 | 0.053 |
| Noisy, sigma 0.70 | 6.90 (5–9) | 0.632 | 0.412 |

### Noisy-condition policy comparison

| Mode | Local-density known coverage on clear groups | Margin OOD acceptance: directional / radial / dense novel | Margin ambiguous-known coverage / selective accuracy |
|---|---:|---:|---:|
| Freeze concepts, recalibrate | 97.6% | 100.0% / 92.9% / 92.2% | 78.9% / 69.0% |
| Refit concepts, recalibrate | 95.3% | 90.1% / 92.5% / 79.3% | 82.2% / 69.3% |
| Refit concepts, freeze calibration | 94.9% | 92.4% / 92.1% / 82.9% | 82.4% / 68.9% |

Local-density OOD acceptance was 0% across all three OOD geometries in all modes. However, local-density ambiguous-known coverage was only 32.9% / 32.7% / 30.9% for the three modes, with 99.9% / 99.2% / 100% selective accuracy among accepted observations.

Under clean training, the partition Jaccard was 1.0 and all three modes behaved similarly. The prototype-margin policy nevertheless accepted 100% of directional OOD, about 37% of radial OOD, and 0% of dense-novel OOD. This reinforces that margin is not a general OOD detector.

### Interpretation

1. Noise substantially changed the discovered partition: mean concept count rose from 3.0 to 6.9, partition Jaccard fell to 0.632, and prototype drift rose to 0.412. Concept formation instability is therefore a real contributor in this synthetic setup.
2. Freezing the reference concepts changed downstream rejection outcomes. In the noisy condition, local-density known coverage rose to 97.6% (versus 95.3% with full refitting), while margin OOD acceptance shifted materially for directional and dense-novel geometries.
3. Freezing calibration while refitting concepts also changed outcomes, but it did not produce a consistent advantage. The three modes trade coverage and OOD acceptance differently.
4. Local density rejected all tested OOD points but paid for it with very low coverage on ambiguous known samples. Boundary ambiguity remains distinct from OOD.
5. These are diagnostic ablations, not causal proof. Six seeds, overlapping subsamples, one reference replicate per seed, and four synthetic geometries do not justify a production policy choice.

The first unequal-budget run remains documented as a preliminary method correction; its artifact is not used for these final findings.
