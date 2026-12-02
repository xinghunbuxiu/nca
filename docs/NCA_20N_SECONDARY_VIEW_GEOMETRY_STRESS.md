# NCA-2.0n — Secondary-view geometry stress test

## Question

How brittle is the NCA-2.0m two-means/silhouette split diagnostic when the secondary observation geometry changes? In particular, can it distinguish a pure elongated/skewed distribution from mixtures with unequal density, partial overlap, irrelevant dimensions, or scale imbalance?

## Protocol

- Eight deterministic seeds (61–68) across eight scenarios: three pure controls and five mixed controls, for 64 cases.
- Each case supplies all observations as one hypothetical primary-view cluster. This intentionally isolates the secondary-view diagnostic; it does not test primary ConceptLearner candidate discovery.
- The evaluator runs deterministic farthest-pair two-means and silhouette. The fixed decision threshold remains 0.55, inherited from NCA-2.0m.
- A diagnostic threshold sweep (0.35, 0.45, 0.55, 0.65, 0.75) is reported as sensitivity information only; it does not select a new threshold.
- Hidden group labels are read only after the geometric decision to score pure-vs-mixed outcomes.
- Production `nca/concepts.py` remains unchanged.

## Scenarios

Pure controls:
1. Isotropic Gaussian.
2. Elongated unimodal Gaussian.
3. Skewed unimodal log-normal-like distribution.

Mixed controls:
4. Clearly separated groups.
5. Unequal-density / imbalanced-support groups (36 vs 12).
6. Partial-overlap groups.
7. A useful signal plus seven high-variance irrelevant dimensions.
8. A lower-scale signal competing with a larger-scale nuisance dimension.

## Metrics

Report false split signals among pure cases, split-signal rate among mixed cases, per-scenario silhouette means, and threshold-sweep counts. These metrics are separate from abstention/coverage in NCA-2.0m because this experiment supplies complete, sufficiently large clusters by construction.

## Limits

All scenarios are synthetic and deliberately small. The test isolates one geometric diagnostic under a known set of transformations; it does not establish semantic concept detection or real-world calibration. A threshold sweep is not permission to tune against hidden labels. No automatic split/merge and no production integration are authorized.

## Run

`python -m unittest tests.test_secondary_view_geometry_stress -v`

`python -m experiments.evaluate_secondary_view_geometry_stress`


## Exact-head results

- Implementation HEAD `b5d9b89a60c3389ecaedf3a5346c797b43a64040` passed Push Run #46841534631 and PR Run #46841546441. The PR artifact `15584112638` was downloaded and parsed; all six evaluator assertions passed.
- 64 cases: 24 pure and 40 mixed. At the frozen 0.55 threshold, pure false-split count was 10/24 (41.7%); mixed split-signal count was 16/40 (40.0%).
- Per scenario (8 seeds each): isotropic pure 0/8 false splits; elongated pure 4/8; skewed pure 6/8; clearly separated mixture 8/8 detected; unequal-density mixture 8/8 detected; partial-overlap mixture 0/8 detected; irrelevant-dimension mixture 0/8 detected; scale-imbalance mixture 0/8 detected.
- Mean silhouette by scenario: 0.352, 0.540, 0.594, 0.827, 0.780, 0.361, 0.121, and 0.488 respectively in the scenario order above.
- Threshold sweep showed that 0.75 yielded zero false splits in these 24 pure cases while retaining 16/40 mixed detections. This is a post-hoc sensitivity observation on the same synthetic cases, not a validated operating threshold and must not be promoted to production.

## Interpretation

The diagnostic is strongly geometry-dependent. It spuriously splits some elongated and skewed single distributions, while missing partial-overlap mixtures and mixtures whose signal is obscured by nuisance dimensions or scale imbalance. The same fixed threshold therefore has both a substantial false-split rate and a low mixed-detection rate in this test. This is not a semantic purity detector. No automatic split/merge or production integration is justified.
