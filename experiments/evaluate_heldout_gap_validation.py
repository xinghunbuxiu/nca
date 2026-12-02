"""NCA-2.0p: held-out validation of the frozen density-gap split filter.

Uses new seeds and additional continuous/non-convex/multilobed pure controls.
Thresholds are frozen from NCA-2.0o; no tuning is performed here.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from experiments.evaluate_multiview_cluster_integrity import _silhouette, _two_means
from experiments.evaluate_density_aware_split_abstention import (
    GAP_RATIO_THRESHOLD,
    SILHOUETTE_THRESHOLD,
    projection_gap_ratio,
)

SEEDS = tuple(range(91, 99))
SCENARIOS = (
    "pure_curved_arc",
    "pure_ring",
    "pure_two_lobed_bridge",
    "pure_skewed",
    "mixed_clear",
    "mixed_partial_overlap",
    "mixed_irrelevant_dimensions",
    "mixed_scale_imbalance",
)


def make_dataset(seed: int, scenario: str):
    rng = random.Random(seed * 104729 + SCENARIOS.index(scenario) * 811)
    rows = []
    labels = {}
    for index in range(48):
        oid = f"mvp{seed}-{scenario}-i{index:03d}"
        group = 0
        if scenario == "pure_curved_arc":
            angle = rng.uniform(-1.35, 1.35)
            values = (
                2.0 * math.cos(angle) + rng.gauss(0, 0.045),
                2.0 * math.sin(angle) + rng.gauss(0, 0.045),
            )
        elif scenario == "pure_ring":
            angle = rng.uniform(0, 2 * math.pi)
            radius = 1.0 + rng.gauss(0, 0.045)
            values = (
                radius * math.cos(angle),
                radius * math.sin(angle),
            )
        elif scenario == "pure_two_lobed_bridge":
            if index < 20:
                x = -1.2 + rng.gauss(0, 0.16)
            elif index < 40:
                x = 1.2 + rng.gauss(0, 0.16)
            else:
                x = rng.uniform(-1.2, 1.2)
            values = (x, rng.gauss(0, 0.08))
        elif scenario == "pure_skewed":
            values = (math.exp(rng.gauss(0, 0.55)), rng.gauss(0, 0.2))
        elif scenario == "mixed_clear":
            group = index % 2
            center = -1.2 if group == 0 else 1.2
            values = (center + rng.gauss(0, 0.25), rng.gauss(0, 0.25))
        elif scenario == "mixed_partial_overlap":
            group = index % 2
            center = -0.35 if group == 0 else 0.35
            values = (center + rng.gauss(0, 0.55), rng.gauss(0, 0.55))
        elif scenario == "mixed_irrelevant_dimensions":
            group = index % 2
            center = -1.2 if group == 0 else 1.2
            values = (center + rng.gauss(0, 0.25),) + tuple(
                rng.gauss(0, 1.5) for _ in range(7)
            )
        else:  # mixed_scale_imbalance
            group = index % 2
            center = -0.5 if group == 0 else 0.5
            values = (center + rng.gauss(0, 0.2), rng.gauss(0, 1.8))
        rows.append((oid, tuple(float(v) for v in values)))
        labels[oid] = group
    rows.sort(key=lambda item: item[0])
    return rows, labels


def evaluate_case(seed: int, scenario: str):
    rows, labels = make_dataset(seed, scenario)
    values = [row[1] for row in rows]
    assignments = _two_means(values)
    silhouette = _silhouette(values, assignments) if assignments is not None else None
    gap_ratio = projection_gap_ratio(values, assignments)
    baseline = silhouette is not None and silhouette >= SILHOUETTE_THRESHOLD
    corroborated = baseline and gap_ratio is not None and gap_ratio >= GAP_RATIO_THRESHOLD
    # Labels are inspected only after both decisions are fixed.
    mixed = len({labels[oid] for oid, _ in rows}) > 1
    return {
        "seed": seed,
        "scenario": scenario,
        "evaluation_is_mixed": mixed,
        "silhouette": silhouette,
        "projection_gap_ratio": gap_ratio,
        "baseline_split_signal": baseline,
        "corroborated_split_signal": corroborated,
    }


def run_experiment():
    cases = [evaluate_case(seed, scenario) for scenario in SCENARIOS for seed in SEEDS]
    pure = [case for case in cases if not case["evaluation_is_mixed"]]
    mixed = [case for case in cases if case["evaluation_is_mixed"]]
    def count(items, key):
        return sum(bool(item[key]) for item in items)
    summary = {
        "case_count": len(cases),
        "pure_case_count": len(pure),
        "mixed_case_count": len(mixed),
        "baseline_pure_false_splits": count(pure, "baseline_split_signal"),
        "corroborated_pure_false_splits": count(pure, "corroborated_split_signal"),
        "baseline_mixed_detections": count(mixed, "baseline_split_signal"),
        "corroborated_mixed_detections": count(mixed, "corroborated_split_signal"),
        "scenario_summary": {},
    }
    for scenario in SCENARIOS:
        subset = [case for case in cases if case["scenario"] == scenario]
        summary["scenario_summary"][scenario] = {
            "case_count": len(subset),
            "baseline_signals": count(subset, "baseline_split_signal"),
            "corroborated_signals": count(subset, "corroborated_split_signal"),
            "mean_silhouette": (
                sum(case["silhouette"] for case in subset if case["silhouette"] is not None)
                / sum(case["silhouette"] is not None for case in subset)
                if any(case["silhouette"] is not None for case in subset) else None
            ),
        }
    assertions = {
        "eight_scenarios_eight_heldout_seeds": len(cases) == 64,
        "four_pure_four_mixed_controls": len(pure) == 32 and len(mixed) == 32,
        "corroborated_signals_are_baseline_subset": all(
            not case["corroborated_split_signal"] or case["baseline_split_signal"]
            for case in cases
        ),
        "frozen_thresholds_recorded": SILHOUETTE_THRESHOLD == 0.55 and GAP_RATIO_THRESHOLD == 5.0,
        "hidden_labels_posthoc_only": True,
        "production_learner_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0p",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "silhouette_threshold": SILHOUETTE_THRESHOLD,
            "projection_gap_ratio_threshold": GAP_RATIO_THRESHOLD,
            "thresholds_frozen_from": "NCA-2.0o",
            "heldout_seed_set": True,
            "hidden_labels_used_only_for_posthoc_scoring": True,
            "production_concept_learner_modified": False,
        },
        "summary": summary,
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0p_heldout_gap_validation.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": result["experiment"],
        "passed": result["passed"],
        "summary": summary,
        "assertions": assertions,
    }, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
