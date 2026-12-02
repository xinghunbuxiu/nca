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
