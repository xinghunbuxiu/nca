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
