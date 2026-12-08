"""Reproducible, CPU-only comparison of NCA-0.9/1.1/1.2 learners.

Run from the repository root:
    python -m experiments.compare_learners
No external packages or foundation models are used.
"""
from __future__ import annotations

import json
import random
import time
from math import comb
from typing import Iterable

from nca.combination import CombinationRuleLearner
from nca.feature_discovery import FeatureDiscovery, evaluate as evaluate_discovery
from nca.learning import Example, RuleLearner, evaluate as evaluate_single


SEED_TRAIN = 1301
SEED_TEST = 1302
SAMPLES_PER_GROUP_TRAIN = 30
SAMPLES_PER_GROUP_TEST = 20
NOISE_FEATURES = 8
NOISE_PROBABILITY = 0.35
MIN_SUPPORT = 4
MIN_PRECISION = 0.8
MAX_FEATURES = 2


def make_partition(
    seed: int, per_group: int, noise_probability: float = NOISE_PROBABILITY
) -> tuple[Example, ...]:
    """Generate a fixed balanced distribution with an informative conjunction.

    target rows contain signal_a AND signal_b.
    Other rows contain exactly one signal plus negative_marker.
    Independent nuisance features are injected at a fixed probability.
    """
    if not 0.0 <= noise_probability <= 1.0:
        raise ValueError("noise_probability must be between 0 and 1")
    rng = random.Random(seed)
    rows: list[Example] = []
    groups = (
        ("target", "target", ("signal_a", "signal_b")),
        ("negative_a", "other", ("signal_a", "negative_marker")),
        ("negative_b", "other", ("signal_b", "negative_marker")),
    )
    for group, label, base_features in groups:
        for index in range(per_group):
            features = set(base_features)
            for noise_index in range(NOISE_FEATURES):
                if rng.random() < noise_probability:
                    features.add(f"nuisance_{noise_index:02d}")
            rows.append(Example(
                entity=f"{group}_{seed}_{index:03d}",
                features=tuple(sorted(features)),
                label=label,
            ))
    rng.shuffle(rows)
    return tuple(rows)


def _evaluate(learner, rows: Iterable[Example], version: str) -> dict:
    if version == "NCA-0.9":
        report = evaluate_single(learner, rows)
        rule_count = len(learner.rules)
        max_rule_features = 1 if rule_count else 0
        search_size = learner._benchmark_vocabulary_size
    elif version == "NCA-1.1":
        report = _evaluate_predictions(learner, rows)
        rule_count = len(learner.rules)
        max_rule_features = max((len(rule.features) for rule in learner.rules), default=0)
        vocabulary_size = learner._benchmark_vocabulary_size
        search_size = sum(comb(vocabulary_size, i) for i in range(
            1, min(MAX_FEATURES, vocabulary_size) + 1
        ))
    else:
        report = evaluate_discovery(learner, rows)
        rule_count = report["rule_count"]
        max_rule_features = report["max_rule_features"]
        search_size = report["search_size"]

    return {
        "total": report["total"],
        "covered": report["covered"],
        "correct": report["correct"],
        "coverage": report["coverage"],
        "accuracy": report["accuracy"],
        "selective_accuracy": report["selective_accuracy"],
        "rule_count": rule_count,
        "max_rule_features": max_rule_features,
        "search_size": search_size,
    }


def _evaluate_predictions(learner, rows: Iterable[Example]) -> dict:
    rows = tuple(rows)
    correct = covered = 0
    for row in rows:
        prediction = learner.predict(row.entity, row.features)
        is_covered = prediction["status"] == "PREDICTED"
        covered += int(is_covered)
        correct += int(is_covered and prediction["label"] == row.label)
    return {
        "total": len(rows),
        "covered": covered,
        "correct": correct,
        "coverage": covered / len(rows),
        "accuracy": correct / len(rows),
        "selective_accuracy": correct / covered if covered else None,
    }


def run_benchmark() -> dict:
    train = make_partition(SEED_TRAIN, SAMPLES_PER_GROUP_TRAIN)
    test = make_partition(SEED_TEST, SAMPLES_PER_GROUP_TEST)
    train_ids = {row.entity for row in train}
    test_ids = {row.entity for row in test}
    if train_ids & test_ids:
        raise RuntimeError("train/test entity leakage detected")

    learners = (
        ("NCA-0.9", RuleLearner(MIN_SUPPORT, MIN_PRECISION)),
        ("NCA-1.1", CombinationRuleLearner(
            MIN_SUPPORT, MIN_PRECISION, MAX_FEATURES
        )),
        ("NCA-1.2", FeatureDiscovery(
            MIN_SUPPORT, MIN_PRECISION, MAX_FEATURES, max_candidates=10_000
        )),
    )
    results = {}
    for version, learner in learners:
        started = time.perf_counter_ns()
        learner.fit(train)
        fit_ms = (time.perf_counter_ns() - started) / 1_000_000
        learner._benchmark_vocabulary_size = len({
            feature for row in train for feature in row.features
        })
        metrics = _evaluate(learner, test, version)
        metrics["fit_time_ms"] = round(fit_ms, 6)
        results[version] = metrics

    return {
        "experiment": "NCA-1.3 controlled synthetic comparison",
        "seed_train": SEED_TRAIN,
        "seed_test": SEED_TEST,
        "train_size": len(train),
        "test_size": len(test),
        "samples_per_group_train": SAMPLES_PER_GROUP_TRAIN,
        "samples_per_group_test": SAMPLES_PER_GROUP_TEST,
        "noise_features": NOISE_FEATURES,
        "noise_probability": NOISE_PROBABILITY,
        "thresholds": {
            "min_support": MIN_SUPPORT,
            "min_precision": MIN_PRECISION,
            "max_features": MAX_FEATURES,
        },
        "split_policy": "fixed disjoint seeds; test is never passed to fit",
        "results": results,
        "interpretation_boundary": (
            "Synthetic mechanism comparison only; not a real-world or language "
            "understanding benchmark. Fit times are environment-dependent."
        ),
    }


def main() -> None:
    print(json.dumps(run_benchmark(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
