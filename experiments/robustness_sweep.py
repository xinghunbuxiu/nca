"""Multi-seed and noise-level robustness sweep for NCA-0.9/1.1/1.2.

Run from the repository root:
    python -m experiments.robustness_sweep

All data are deterministic synthetic examples. Each scenario uses separate,
disjoint training and held-out seeds. Test rows are never passed to fit.
"""
from __future__ import annotations

import json
import statistics
import time
from typing import Iterable

from nca.combination import CombinationRuleLearner
from nca.feature_discovery import FeatureDiscovery
from nca.learning import RuleLearner
from experiments.compare_learners import (
    MAX_FEATURES,
    MIN_PRECISION,
    MIN_SUPPORT,
    NOISE_FEATURES,
    SAMPLES_PER_GROUP_TEST,
    SAMPLES_PER_GROUP_TRAIN,
    _evaluate,
    make_partition,
)

TRAIN_SEEDS = (2101, 2102, 2103, 2104, 2105)
TEST_SEEDS = (3101, 3102, 3103, 3104, 3105)
NOISE_LEVELS = (0.0, 0.2, 0.35, 0.5, 0.7)
MODEL_NAMES = ("NCA-0.9", "NCA-1.1", "NCA-1.2")
SUMMARY_METRICS = (
    "coverage", "accuracy", "selective_accuracy",
    "rule_count", "search_size", "fit_time_ms",
)


def _make_learners():
    return (
        ("NCA-0.9", RuleLearner(MIN_SUPPORT, MIN_PRECISION)),
        ("NCA-1.1", CombinationRuleLearner(
            MIN_SUPPORT, MIN_PRECISION, MAX_FEATURES
        )),
        ("NCA-1.2", FeatureDiscovery(
            MIN_SUPPORT, MIN_PRECISION, MAX_FEATURES, max_candidates=10_000
        )),
    )


def run_sweep(
    train_seeds: Iterable[int] = TRAIN_SEEDS,
    test_seeds: Iterable[int] = TEST_SEEDS,
    noise_levels: Iterable[float] = NOISE_LEVELS,
) -> dict:
    train_seeds = tuple(train_seeds)
    test_seeds = tuple(test_seeds)
    noise_levels = tuple(noise_levels)
    if not train_seeds or len(train_seeds) != len(test_seeds):
        raise ValueError("train/test seed lists must be non-empty and paired")
    if len(set(train_seeds)) != len(train_seeds) or len(set(test_seeds)) != len(test_seeds):
        raise ValueError("seed lists must not contain duplicates")
    if any(train == test for train, test in zip(train_seeds, test_seeds)):
        raise ValueError("paired train/test seeds must differ")
    if not noise_levels or any(not 0.0 <= value <= 1.0 for value in noise_levels):
        raise ValueError("noise levels must be non-empty values between 0 and 1")

    scenarios = []
    for train_seed, test_seed in zip(train_seeds, test_seeds):
        for noise_probability in noise_levels:
            train = make_partition(
                train_seed, SAMPLES_PER_GROUP_TRAIN, noise_probability
            )
            test = make_partition(
                test_seed, SAMPLES_PER_GROUP_TEST, noise_probability
            )
            train_ids = {row.entity for row in train}
            test_ids = {row.entity for row in test}
            if train_ids & test_ids:
                raise RuntimeError("train/test entity leakage detected")

            model_results = {}
            for version, learner in _make_learners():
                started = time.perf_counter_ns()
                learner.fit(train)
                fit_ms = (time.perf_counter_ns() - started) / 1_000_000
                learner._benchmark_vocabulary_size = len({
                    feature for row in train for feature in row.features
                })
                metrics = _evaluate(learner, test, version)
                metrics["fit_time_ms"] = round(fit_ms, 6)
                model_results[version] = metrics

            baseline = model_results["NCA-0.9"]
            pair = model_results["NCA-1.1"]
            discovered = model_results["NCA-1.2"]
            scenarios.append({
                "train_seed": train_seed,
                "test_seed": test_seed,
                "noise_probability": noise_probability,
                "train_size": len(train),
                "test_size": len(test),
                "train_test_ids_disjoint": True,
                "models": model_results,
                "comparisons": {
                    "nca_11_coverage_gt_09": pair["coverage"] > baseline["coverage"],
                    "nca_11_accuracy_gt_09": pair["accuracy"] > baseline["accuracy"],
                    "nca_12_coverage_gt_09": discovered["coverage"] > baseline["coverage"],
                    "nca_12_accuracy_gt_09": discovered["accuracy"] > baseline["accuracy"],
                    "nca_12_matches_11_coverage_accuracy": (
                        discovered["coverage"] == pair["coverage"]
                        and discovered["accuracy"] == pair["accuracy"]
                    ),
                    "nca_12_rule_count_le_11": (
                        discovered["rule_count"] <= pair["rule_count"]
                    ),
                },
            })

    summaries = {}
    for model in MODEL_NAMES:
        summaries[model] = {}
        for metric in SUMMARY_METRICS:
            values = [
                scenario["models"][model][metric]
                for scenario in scenarios
                if scenario["models"][model][metric] is not None
            ]
            summaries[model][metric] = {
                "count": len(values),
                "mean": statistics.fmean(values) if values else None,
                "population_stddev": statistics.pstdev(values) if values else None,
                "min": min(values) if values else None,
                "max": max(values) if values else None,
            }

    comparison_keys = tuple(scenarios[0]["comparisons"])
    comparison_rates = {
        key: {
            "passed": sum(bool(s["comparisons"][key]) for s in scenarios),
            "total": len(scenarios),
            "rate": sum(bool(s["comparisons"][key]) for s in scenarios) / len(scenarios),
        }
        for key in comparison_keys
    }
    return {
        "experiment": "NCA-1.4 multi-seed noise robustness sweep",
        "train_seeds": list(train_seeds),
        "test_seeds": list(test_seeds),
        "noise_levels": list(noise_levels),
        "scenario_count": len(scenarios),
        "samples_per_group_train": SAMPLES_PER_GROUP_TRAIN,
        "samples_per_group_test": SAMPLES_PER_GROUP_TEST,
        "noise_features": NOISE_FEATURES,
        "thresholds": {
            "min_support": MIN_SUPPORT,
            "min_precision": MIN_PRECISION,
            "max_features": MAX_FEATURES,
        },
        "split_policy": "paired distinct seeds per scenario; test rows never passed to fit",
        "per_scenario": scenarios,
        "aggregate": {
            "metrics": summaries,
            "comparison_rates": comparison_rates,
        },
        "interpretation_boundary": (
            "Deterministic synthetic robustness study only. Noise consists of "
            "independent nuisance-feature additions, not adversarial corruption "
            "or real-world distribution shift. Runtime is environment-dependent."
        ),
    }


def main() -> None:
    print(json.dumps(run_sweep(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
