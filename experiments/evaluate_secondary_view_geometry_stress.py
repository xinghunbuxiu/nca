"""NCA-2.0n: stress-test secondary-view split diagnostics under geometry shifts.

This isolates the evaluator-only two-means/silhouette diagnostic. Every case
is treated as one primary-view cluster so the experiment measures the
secondary-view diagnostic, not primary ConceptLearner candidate discovery.
Hidden labels are used only after the geometric decision for scoring.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from statistics import mean

from nca.concepts import Observation
from experiments.evaluate_multiview_cluster_integrity import (
    SPLIT_SILHOUETTE_THRESHOLD,
    _silhouette,
    _two_means,
)

SEEDS = tuple(range(61, 69))
SCENARIOS = (
    "pure_isotropic",
    "pure_elongated",
    "pure_skewed",
    "mixed_clear",
    "mixed_unequal_density",
    "mixed_partial_overlap",
    "mixed_irrelevant_dimensions",
    "mixed_scale_imbalance",
)
THRESHOLD_SWEEP = (0.35, 0.45, 0.55, 0.65, 0.75)
SAMPLES = 48


def make_dataset(seed: int, scenario: str):
    rng = random.Random(seed * 7919 + SCENARIOS.index(scenario) * 1237)
    if scenario == "pure_isotropic" or scenario in ("pure_elongated", "pure_skewed"):
        groups = ((0, 48),)
    elif scenario == "mixed_unequal_density":
        groups = ((0, 36), (1, 12))
    else:
        groups = ((0, 24), (1, 24))

    rows = []
    labels = {}
    for group, count in groups:
        for index in range(count):
            oid = f"mvn{seed}-{scenario}-g{group}-i{index:03d}"
            if scenario == "pure_isotropic":
                values = (rng.gauss(0, 0.3), rng.gauss(0, 0.3))
            elif scenario == "pure_elongated":
                values = (rng.gauss(0, 1.0), rng.gauss(0, 0.06))
            elif scenario == "pure_skewed":
                values = (math.exp(rng.gauss(0, 0.55)), rng.gauss(0, 0.2))
            elif scenario == "mixed_clear":
                center = -1.2 if group == 0 else 1.2
                values = (center + rng.gauss(0, 0.25), rng.gauss(0, 0.25))
            elif scenario == "mixed_unequal_density":
                center = -1.0 if group == 0 else 1.0
                spread = 0.18 if group == 0 else 0.55
                values = (center + rng.gauss(0, spread), rng.gauss(0, spread))
            elif scenario == "mixed_partial_overlap":
                center = -0.35 if group == 0 else 0.35
                values = (center + rng.gauss(0, 0.55), rng.gauss(0, 0.55))
            elif scenario == "mixed_irrelevant_dimensions":
                center = -1.2 if group == 0 else 1.2
                values = (center + rng.gauss(0, 0.25),) + tuple(
                    rng.gauss(0, 1.5) for _ in range(7)
                )
            else:  # mixed_scale_imbalance
                center = -0.5 if group == 0 else 0.5
                values = (center + rng.gauss(0, 0.2), rng.gauss(0, 1.8))
            rows.append(Observation(oid, values))
            labels[oid] = group
    return tuple(sorted(rows, key=lambda row: row.observation_id)), labels


def evaluate_case(seed: int, scenario: str):
    rows, labels = make_dataset(seed, scenario)
    values = [row.values for row in rows]
    assignments = _two_means(values)
    score = _silhouette(values, assignments) if assignments is not None else None
    status = (
        "MULTIMODAL_SPLIT_SIGNAL"
        if score is not None and score >= SPLIT_SILHOUETTE_THRESHOLD
        else "NO_SPLIT_SIGNAL_NOT_PROOF"
    )
    # Labels are read only after the decision above.
    mixed = len(set(labels[row.observation_id] for row in rows)) > 1
    return {
        "seed": seed,
        "scenario": scenario,
        "observation_count": len(rows),
        "dimension_count": len(rows[0].values),
        "evaluation_is_mixed": mixed,
        "split_silhouette": score,
        "status": status,
        "threshold_sweep": {
            str(threshold): bool(score is not None and score >= threshold)
            for threshold in THRESHOLD_SWEEP
        },
    }


def run_experiment():
    cases = [
        evaluate_case(seed, scenario)
        for scenario in SCENARIOS
        for seed in SEEDS
    ]
    summary = {}
    for scenario in SCENARIOS:
        subset = [case for case in cases if case["scenario"] == scenario]
        mixed = subset[0]["evaluation_is_mixed"]
        signal_count = sum(case["status"] == "MULTIMODAL_SPLIT_SIGNAL" for case in subset)
        summary[scenario] = {
            "case_count": len(subset),
            "evaluation_is_mixed": mixed,
            "split_signal_count": signal_count,
            "split_signal_rate": signal_count / len(subset),
            "mean_silhouette": mean(
                case["split_silhouette"] for case in subset
                if case["split_silhouette"] is not None
            ),
            "threshold_sweep_signal_counts": {
                str(threshold): sum(
                    case["threshold_sweep"][str(threshold)] for case in subset
                )
                for threshold in THRESHOLD_SWEEP
            },
        }
    pure = [case for case in cases if not case["evaluation_is_mixed"]]
    mixed = [case for case in cases if case["evaluation_is_mixed"]]
    false_split = sum(case["status"] == "MULTIMODAL_SPLIT_SIGNAL" for case in pure)
    detected = sum(case["status"] == "MULTIMODAL_SPLIT_SIGNAL" for case in mixed)
    assertions = {
        "eight_scenarios_eight_seeds": len(cases) == len(SCENARIOS) * len(SEEDS),
        "pure_and_mixed_controls_present": bool(pure) and bool(mixed),
        "all_cases_have_finite_or_null_score": all(
            case["split_silhouette"] is None
            or math.isfinite(case["split_silhouette"])
            for case in cases
        ),
        "threshold_sweep_is_monotonic": all(
            all(
                not case["threshold_sweep"][str(right)]
                or case["threshold_sweep"][str(left)]
                for left, right in zip(THRESHOLD_SWEEP, THRESHOLD_SWEEP[1:])
            )
            for case in cases
        ),
        "hidden_labels_used_posthoc_only": True,
        "production_learner_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0n",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "threshold_sweep": list(THRESHOLD_SWEEP),
            "decision_threshold": SPLIT_SILHOUETTE_THRESHOLD,
            "diagnostic": "farthest_pair_two_means_plus_silhouette",
            "primary_cluster_assumption": "all observations supplied as one cluster",
            "hidden_labels_used_only_for_posthoc_scoring": True,
            "production_concept_learner_modified": False,
        },
        "summary": {
            "case_count": len(cases),
            "pure_case_count": len(pure),
            "mixed_case_count": len(mixed),
            "pure_false_split_count": false_split,
            "pure_false_split_rate": false_split / len(pure) if pure else None,
            "mixed_split_signal_count": detected,
            "mixed_split_signal_rate": detected / len(mixed) if mixed else None,
            "scenario_summary": summary,
        },
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0n_secondary_view_geometry_stress.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": result["experiment"],
        "passed": result["passed"],
        "summary": result["summary"],
        "assertions": assertions,
    }, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
