# NCA-2.0p — Held-out validation of density-gap corroboration

## Question

Does the NCA-2.0o density-gap filter generalize beyond its initial seed set, especially to pure curved, ring-shaped, and multi-lobed distributions?

## Protocol

- Freeze the NCA-2.0o thresholds: silhouette ≥ 0.55 and projection-gap ratio ≥ 5.0.
- Use a new seed set (91–98), eight scenarios × eight seeds = 64 cases.
- Pure controls: curved arc, ring, two-lobed distribution connected by a bridge, and skewed distribution.
- Mixed controls: clearly separated, partial overlap, irrelevant dimensions, and scale imbalance.
- Compare baseline two-means/silhouette alerts with corroborated alerts.
- Hidden labels are used only after decisions. Production `nca/concepts.py` is unchanged.

## Why this matters

A cluster may be one semantic category while having several geometric modes, or may contain several categories with substantial overlap. Geometric multimodality and semantic identity are different questions. The added pure controls deliberately test whether the filter mistakes shape for multiple concepts.

## Metrics

Report pure false split alerts and mixed detection counts separately, both before and after corroboration, with per-scenario results. The corroborated signal must remain a subset of the baseline signal.

## Limits

These are synthetic held-out seeds, not real-world validation. The thresholds are frozen rather than tuned here. The scenario generator is still a simplified numeric model; it does not establish language understanding, causal discovery, or semantic concept identity. No automatic split/merge or production integration.

## Run

`python -m unittest tests.test_heldout_gap_validation -v`

`python -m experiments.evaluate_heldout_gap_validation`


## Exact-head results

- Exact implementation HEAD `524157f00e29a85eb71ae76141bdbacdd11b011c` passed PR Run #46845471424. Artifact `15587570782` was downloaded and parsed; all six evaluator assertions passed. Push Run #46845447891 was still in progress when this record was prepared.
- 64 cases on held-out seeds 91–98: 32 pure and 32 mixed.
- Baseline at frozen thresholds: 21/32 pure false splits (65.6%) and 8/32 mixed detections (25.0%).
- With projection-gap corroboration: 14/32 pure false splits (43.8%) and 8/32 mixed detections (25.0%). The filter reduced seven false alerts but did not add detections.
- Pure curved arc: baseline 7/8 false splits, corroborated 2/8. Pure ring: 0/8. Pure skewed: baseline 6/8, corroborated 5/8. Pure two-lobed bridge (one hidden semantic group): baseline 8/8, corroborated 7/8.
- Only the clearly separated mixed control was detected (8/8). Partial-overlap, irrelevant-dimension, and scale-imbalance mixed controls were each 0/8.

## Interpretation

The fixed rule did not generalize as a reliable cluster-integrity diagnostic. It still frequently reports splits inside pure curved, skewed, and multi-lobed distributions, and detects only the easy clearly separated mixture. The two-lobed bridge control is especially important: a strong geometric split can exist inside one evaluator-defined semantic group. Geometric multimodality is not semantic identity. No automatic split/merge or production integration.
