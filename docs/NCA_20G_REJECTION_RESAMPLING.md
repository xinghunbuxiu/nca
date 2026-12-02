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
