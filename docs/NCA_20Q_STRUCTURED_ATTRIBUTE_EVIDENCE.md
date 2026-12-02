# NCA-2.0q — Structured attribute evidence and semantic-identity boundaries

## Question

After NCA-2.0p showed that geometric multimodality is not semantic identity, can independently observed structured attributes help compare candidate identity when geometry disagrees? When attributes are missing, contradictory, or observationally identical across hidden groups, does the system abstain or avoid making a final identity claim?

## Protocol

- Seven synthetic scenarios × eight seeds (101–108) = 56 datasets.
- Each dataset has 48 observations and 1,128 unordered pairs.
- Compare two channels independently:
  - Numeric geometry: SAME_CANDIDATE at distance ≤ 1.0; DIFFERENT_CANDIDATE at distance ≥ 2.0; otherwise UNKNOWN_GEOMETRY.
  - Structured attributes: four fields (function, shape, material, usage); require at least three shared fields; at least three matches yields SAME_CANDIDATE, at least three mismatches yields DIFFERENT_CANDIDATE, otherwise UNKNOWN_CONFLICT.
- Scenarios include one semantic group with two distant geometric modes, different groups with overlapping or separated geometry, attribute collision/non-identifiability, missing fields, conflicting profiles, and noisy attributes.
- Hidden group labels are used only after decisions for pairwise scoring. No hidden labels enter either comparator.
- Production `nca/concepts.py` is unchanged.

## Important semantics

SAME_CANDIDATE and DIFFERENT_CANDIDATE are evidence-based proposals, not confirmed semantic identity. A candidate can be wrong when observable attributes collide across different hidden groups. Missing and conflicting attributes remain UNKNOWN. Geometry and attribute channels are reported separately; this experiment does not yet define a final fusion policy.

## Metrics

For each channel and scenario, report pair count, decision coverage, accuracy among decided pairs, false same candidates, false different candidates, and UNKNOWN status counts.

## Limits

The attribute values are synthetic structured observations, not automatically extracted language semantics. The experiment tests whether a bounded evidence comparator uses those supplied fields consistently; it does not learn the fields from raw text, prove their truth, or establish source independence. No final identity decisions, automatic concept merges, or production integration.

## Run

`python -m unittest tests.test_structured_attribute_evidence -v`

`python -m experiments.evaluate_structured_attribute_evidence`


## Failure retained and correction

- Earlier exact-head runs failed after the focused seven unit tests passed. The evaluator attempted to average `accuracy_when_decided` values when a scenario had zero decided attribute pairs; the metric is legitimately undefined (`None`), not zero.
- The evaluator now uses `_mean_metric`, which excludes undefined values and returns `None` when no case defines the metric. A regression test covers both all-undefined and mixed defined/undefined inputs.
- The failed runs remain part of the experiment history; only the newer exact-head runs can establish validation success.


## Exact-head results

- Exact docs/test HEAD: 58f0b19a97bb1df8bf254042a01552011e45fede.
- Push CI Run #46848545873 and PR CI Run #46848555218 both passed on that exact SHA. The full suite ran 320 tests; the NCA-2.0q focused suite ran 8 tests. The evaluator artifact was downloaded and parsed from both runs (Push artifact 15587034420; PR artifact 15588075867). All six evaluator assertions passed.
- 56 datasets × 1,128 pairs = 63,168 pairs.
- Same evaluator-defined group with two distant geometry modes: geometry accuracy among decided pairs averaged 0.489 and generated 576 false DIFFERENT candidates per dataset; attribute channel coverage and decided accuracy were both 1.0.
- Different groups with overlapping geometry: geometry accuracy averaged 0.490 with about 560 false SAME candidates per dataset; attribute coverage and decided accuracy were both 1.0 in this synthetic control.
- Different groups with identical observable attributes: attribute coverage was 1.0 but accuracy was 0.489, with 576 false SAME candidates per dataset. This is the explicit non-identifiability result: no comparator can recover hidden distinctions absent from its inputs.
- Missing attribute fields: attribute coverage 0; accuracy remains undefined (null), not zero. Conflicting profiles: attribute coverage 0.489 and decided accuracy 1.0. Noisy attributes: decided accuracy 0.915, coverage 0.834, and 80 false DIFFERENT candidates per dataset on average.
- All results are synthetic and evaluator-defined. SAME_CANDIDATE/DIFFERENT_CANDIDATE remain proposals, not identity proof. Production nca/concepts.py remains unchanged.
