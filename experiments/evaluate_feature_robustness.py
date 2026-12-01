"""NCA-2.0d: multi-seed stress tests for unsupervised feature geometry.

Transforms are fitted only on training observations. Hidden group labels are kept
outside preprocessing and are used solely to score held-out pairwise geometry.
This evaluator deliberately reports failures instead of assuming robust scaling wins.
"""
from __future__ import annotations

import json
import random
from bisect import bisect_left, bisect_right
from pathlib import Path
from statistics import median
from math import sqrt

from nca.concepts import Observation
from experiments.evaluate_feature_relevance import (
    apply_scaler, fit_scaler,
)


SEEDS = (13, 23, 41, 59, 71)
SCENARIOS = (
    "gaussian_baseline",
    "heavy_tailed_noise",
    "outlier_contamination",
    "correlated_noise",
    "dimensionality_30",
    "distribution_drift",
)


def _normal(rng, kind):
    if kind == "heavy_tailed_noise":
        # Student-t with 3 degrees of freedom, generated as Z / sqrt(chi2_3 / 3).
        z = rng.gauss(0.0, 1.0)
        chi = sum(rng.gauss(0.0, 1.0) ** 2 for _ in range(3))
        return z / sqrt(chi / 3.0)
    return rng.gauss(0.0, 1.0)


def make_partition(kind, seed, count_per_group=36, split="train"):
    rng = random.Random(seed + (0 if split == "train" else 100_003))
    centers = ((0.0, 0.0), (4.0, 0.0), (0.0, 4.0))
    rows, labels = [], {}
    dimensions = 30 if kind == "dimensionality_30" else 12
    for group, center in enumerate(centers):
        for index in range(count_per_group):
            x = center[0] + rng.gauss(0.0, 0.35)
            y = center[1] + rng.gauss(0.0, 0.35)
            if kind == "distribution_drift" and split == "test" and group == 0:
                # A partial group-specific drift intentionally moves group 0 toward group 1.
                x += 1.8
            values = [x, y]
            common = _normal(rng, kind)
            for dim in range(2, dimensions):
                if kind == "correlated_noise":
                    noise = 3.0 * common + 0.15 * rng.gauss(0.0, 1.0)
                else:
                    noise = 3.0 * _normal(rng, kind)
                if kind == "outlier_contamination" and rng.random() < 0.035:
                    noise += rng.choice((-1.0, 1.0)) * 80.0
                values.append(noise)
            oid = f"{kind}-{split}-s{seed}-g{group}-{index:03d}"
            rows.append(Observation(oid, tuple(values)))
            labels[oid] = group
    return rows, labels


def heldout_distance_auc(rows, labels):
    """AUC with half credit for ties, computed in O(P log P)."""
    same, different = [], []
    for i, left in enumerate(rows):
        for right in rows[i + 1:]:
            distance = sqrt(sum((a - b) ** 2 for a, b in zip(left.values, right.values)))
            target = same if labels[left.observation_id] == labels[right.observation_id] else different
            target.append(distance)
    different.sort()
    wins = ties = 0
    for positive in same:
        left = bisect_left(different, positive)
        right = bisect_right(different, positive)
        wins += len(different) - right
        ties += right - left
    return (wins + 0.5 * ties) / (len(same) * len(different))


def evaluate_seed(kind, seed, count_per_group=36):
    train, _ = make_partition(kind, seed, count_per_group, "train")
    test, labels = make_partition(kind, seed, count_per_group, "test")
    pipelines = {}
    for method in ("raw", "zscore", "robust"):
        fitted = fit_scaler(train, method)
        transformed = apply_scaler(test, fitted)
        pipelines[method] = heldout_distance_auc(transformed, labels)
    return {
        "seed": seed,
        "train_observations": len(train),
        "heldout_observations": len(test),
        "dimensions": len(train[0].values),
        "heldout_pairwise_distance_auc": pipelines,
    }


def summarize(values):
    ordered = sorted(values)
    return {
        "mean": sum(values) / len(values),
        "median": median(values),
        "minimum": min(values),
        "maximum": max(values),
        "range": max(values) - min(values),
        "per_seed": ordered,
    }


def run_experiment():
    scenarios = {}
    for kind in SCENARIOS:
        runs = [evaluate_seed(kind, seed) for seed in SEEDS]
        scenarios[kind] = {
            "runs": runs,
            "summary": {
                method: summarize([
                    run["heldout_pairwise_distance_auc"][method] for run in runs
                ])
                for method in ("raw", "zscore", "robust")
            },
        }

    drift = scenarios["distribution_drift"]["summary"]
    baseline = scenarios["gaussian_baseline"]["summary"]
    assertions = {
        "five_independent_seeds_per_scenario": all(
            len(scenarios[kind]["runs"]) == len(SEEDS) for kind in SCENARIOS),
        "all_methods_report_finite_auc": all(
            0.0 <= score <= 1.0
            for kind in SCENARIOS
            for run in scenarios[kind]["runs"]
            for score in run["heldout_pairwise_distance_auc"].values()),
        "high_dimensional_scenario_really_has_30_dimensions": (
            scenarios["dimensionality_30"]["runs"][0]["dimensions"] == 30),
        "drift_is_measured_separately_from_stationary_baseline": (
            drift["robust"]["median"] < baseline["robust"]["median"]),
        "robust_scaling_is_not_universally_best_under_outliers": (
            scenarios["outlier_contamination"]["summary"]["robust"]["mean"]
            < scenarios["outlier_contamination"]["summary"]["zscore"]["mean"]),
    }
    result = {
        "experiment": "NCA-2.0d",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "train_observations_per_seed": 108,
            "heldout_observations_per_seed": 108,
            "labels_used_for_preprocessing": False,
            "preprocessing_fit_on_training_only": True,
            "heldout_labels_used_only_for_scoring": True,
            "metric": "held-out pairwise distance AUC",
            "auc_interpretation": "probability a same-group pair is closer than a different-group pair",
            "heavy_tail": "Student-t with 3 degrees of freedom",
            "outlier_contamination": "3.5% per noise coordinate, magnitude 80",
            "correlated_noise": "shared latent noise plus small independent noise",
            "distribution_drift": "held-out group 0 shifts 1.8 units toward group 1",
        },
        "scenarios": scenarios,
        "assertions": assertions,
        "passed": all(assertions.values()),
        "claims": {
            "robust_scaling_universally_best": False,
            "general_unsupervised_feature_relevance_solved": False,
            "distribution_shift_detected_or_adapted": False,
            "semantic_understanding_proven": False,
            "causality_proven": False,
            "general_intelligence_proven": False,
        },
    }
    output = Path("experiments/results/nca_2_0d_feature_robustness.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["passed"]:
        raise SystemExit("NCA-2.0d robustness protocol assertions failed")
    return result


if __name__ == "__main__":
    run_experiment()
