# NCA-2.0g: repeated resampling and OOD geometry

## Research question

NCA-2.0f used five seeds and one directional OOD geometry. The next question is whether rejection behavior and accepted concept assignments remain stable when the same training pool is repeatedly subsampled, and whether conclusions survive different unknown-data geometries.

## Protocol

- Six base seeds, eight unstratified 80% training subsamples per seed (48 fits per noise condition).
- Two training-noise levels: sigma 0.35 and 0.70.
- Four held-out geometries: directional far OOD, radial far OOD, a dense novel cluster, and an ambiguous near-boundary known population.
- Compare fixed distance, training-only local density, and training-only absolute prototype margin.
- Measure known coverage, OOD acceptance/rejection, selective accuracy, false-confident rate, and per-observation outcome instability across resampled fits.
- The learner receives only observations. Synthetic group IDs are used after fitting for scoring and are not passed to calibration.
- Concepts with insufficient density-calibration support return explicit UNKNOWN; no fallback threshold is fabricated.
- Production ConceptLearner remains unchanged.

## Interpretation

Outcome instability is the fraction of resampled fits that disagree with the modal outcome for a fixed evaluation observation. An outcome includes rejection or the mapped concept assignment. It is a resampling diagnostic, not a probability that a real-world answer is wrong.

A policy that rejects all unknowns but also rejects many known observations is not automatically preferable. Read coverage, error, and instability together. No policy is assumed to win.

## Limitations

The dataset remains synthetic and two-dimensional. Six base seeds and eight subsamples per seed are still limited; subsamples overlap and are not independent bootstrap draws. The four OOD geometries do not cover all possible unknown distributions. No statistical confidence guarantee, real-world semantic evaluation, online adaptation, or production policy integration is claimed.

## Learning-story seed

A child draws a map from a tray of stones, then repeatedly hides 20% of the stones and redraws the map. A visitor comes from far east, from a far-away ring, from a dense new village, or stands between two known villages. The child records whether the answer changes across redrawings. Ask: “If the same visitor gets a different answer when a few stones are hidden, what does that tell us about the map?” The map and stones are teaching analogies, not literal NCA internals.

## Reproduce

```bash
python -m unittest tests.test_rejection_resampling -v
python -m experiments.evaluate_rejection_resampling
```


## First validated results

- Exact tested HEAD: `2aad5c333e0df2de98b32a2b8616b06f847cc47d`.
- Push Run #388 and PR Run #389 succeeded; 263/263 repository tests passed and the NCA-2.0g evaluator passed 5/5 assertions.
- Artifact: `nca-2-0g-rejection-resampling-geometry-results`, ID `15560622534`.
- 6 base seeds × 8 unstratified 80% subsamples = 48 fits per noise level.

### Calibration stability

| Training noise | Local-density threshold mean (range) | Prototype-margin threshold mean (range) | Mean discovered concepts |
|---|---:|---:|---:|
| Clean, sigma 0.35 | 0.546 (0.160) | 3.685 (0.473) | 3.00 |
| Noisy, sigma 0.70 | 1.060 (0.312) | 0.115 (0.236) | 6.90 (range 5–9) |

### Clear known groups and OOD geometry

Known coverage / OOD acceptance across directional, radial, and dense-novel tests:

| Noise / geometry | Fixed distance | Local density | Prototype margin |
|---|---:|---:|---:|
| Clean directional | 100.0 / 0% | 91.2 / 0% | 95.4 / 100% |
| Clean radial | 100.0 / 0% | 91.2 / 0% | 95.4 / 37.0% |
| Clean dense novel | 100.0 / 0% | 91.2 / 0% | 95.4 / 0% |
| Noisy directional | 100.0 / 0% | 95.3 / 0% | 88.7 / 90.1% |
| Noisy radial | 100.0 / 0% | 95.3 / 0% | 88.7 / 92.5% |
| Noisy dense novel | 100.0 / 0% | 95.3 / 0% | 88.7 / 79.3% |

Each cell is known-sample coverage / OOD acceptance. These are finite synthetic results, not universal OOD guarantees.

### Ambiguous near-boundary known samples

| Noise | Fixed coverage / selective accuracy | Local-density coverage / selective accuracy | Margin coverage / selective accuracy |
|---|---:|---:|---:|
| Clean | 93.0% / 69.6% | 30.6% / 100% | 32.5% / 100% |
| Noisy | 100.0% / 67.9% | 32.7% / 99.2% | 82.2% / 69.3% |

This is a key distinction: boundary ambiguity is not OOD. Conservative policies can reduce wrong assignments by rejecting ambiguous known observations, but they pay with much lower coverage. Under noise, the margin policy becomes less conservative and makes many more wrong assignments.

### Outcome instability

- On clear clean geometries, per-observation outcome instability was low: approximately 0–3.2% for density and 0–1.4% for margin.
- Under noisy training, margin instability increased to 8.3–17.4% across the four geometries; density remained around 1.5–4.2%.
- Fixed-distance acceptance is invariant by construction, but accepted concept mapping can still vary in the ambiguous/noisy cases.
- Outcome instability measures disagreement across eight overlapping subsamples, not a real-world error probability.

### Interpretation

1. Prototype-margin failure is geometry-dependent: clean directional OOD acceptance was 100%, radial 37%, and dense-novel 0%. Under noise it accepted 79–93% of the OOD samples across the three geometries.
2. Local density rejected every tested OOD point, but rejected roughly 67–69% of ambiguous near-boundary known points.
3. Fixed distance had full coverage on clear known samples and rejected the tested OOD points, but it assigned ambiguous boundary samples with only about 68–70% selective accuracy.
4. No single policy dominates all axes. Coverage, selective accuracy, OOD rejection, and resampling stability must be considered together.
5. Noisy training increased the discovered concept count from 3 to an average of 6.9. This means some rejection-policy instability is downstream of concept fragmentation, not just threshold calibration.

## Limitations

Subsamples overlap and are not independent bootstrap draws. There are six base seeds, eight subsamples per seed, two-dimensional synthetic data, and only three hand-designed OOD geometries plus one ambiguous-known geometry. No statistical confidence guarantee, real-world semantic evaluation, online adaptation, or production policy integration is claimed.
