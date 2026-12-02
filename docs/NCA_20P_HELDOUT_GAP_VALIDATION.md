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
