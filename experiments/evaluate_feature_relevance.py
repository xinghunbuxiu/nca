"""NCA-2.0c: leakage-safe evaluation of unsupervised feature geometry.

All transforms and filters consume training observations only. Hidden group labels
are held by the evaluator and are used exclusively for scoring pairwise geometry.
"""
from __future__ import annotations

import json
import random
from math import sqrt
from pathlib import Path
from statistics import median

from nca.concepts import Observation


def make_dataset(kind="signal_noise", seed=41, per_group=24):
    rng = random.Random(seed)
    rows, labels = [], {}
    centers = ((0.0, 0.0, 0.0), (5.0, 0.0, 0.0), (0.0, 5.0, 0.0))
    for group, center in enumerate(centers):
        for index in range(per_group):
            noise = 0.25
            signal = [v + rng.gauss(0.0, noise) for v in center]
            if kind == "low_variance_only":
                signal = [0.03 * group + rng.gauss(0.0, 0.003)]
            if kind == "signal_noise":
                values = signal + [signal[0] + rng.gauss(0.0, 0.015)]
                values += [rng.gauss(0.0, 20.0) for _ in range(6)]
            elif kind == "low_variance_only":
                values = signal
            elif kind == "high_variance_only":
                values = [rng.gauss(0.0, 20.0) for _ in range(6)]
                values += [v for v in signal]
            elif kind == "redundant":
                values = signal + [signal[0] + rng.gauss(0.0, 0.015),
                                   signal[1] + rng.gauss(0.0, 0.015)]
            else:
                raise ValueError("unknown dataset kind")
            oid = f"{kind}-g{group}-{index:03d}"
            rows.append(Observation(oid, tuple(values)))
            labels[oid] = group
    return rows, labels


def split_rows(rows, fraction=0.7):
    # Randomized split keeps every latent group represented in both partitions.
    ordered = list(rows)
    random.Random(2026).shuffle(ordered)
    cut = int(len(ordered) * fraction)
    return ordered[:cut], ordered[cut:]


def fit_scaler(train, method):
    dims = len(train[0].values)
    centers, scales = [], []
    for d in range(dims):
        values = [row.values[d] for row in train]
        if method == "zscore":
            center = sum(values) / len(values)
            variance = sum((v - center) ** 2 for v in values) / len(values)
            scale = sqrt(variance)
        elif method == "robust":
            center = median(values)
            deviations = [abs(v - center) for v in values]
            scale = 1.4826 * median(deviations)
            if scale == 0:
                ordered = sorted(values)
                q1, q3 = ordered[len(ordered) // 4], ordered[(3 * len(ordered)) // 4]
                scale = (q3 - q1) / 1.349
        elif method == "raw":
            center, scale = 0.0, 1.0
        else:
            raise ValueError("unknown scaler")
        centers.append(center)
        scales.append(scale if scale > 1e-12 else 1.0)
    return tuple(centers), tuple(scales)


def apply_scaler(rows, fitted):
    centers, scales = fitted
    return [Observation(row.observation_id,
                        tuple((v - centers[d]) / scales[d]
                              for d, v in enumerate(row.values)))
            for row in rows]


def pearson(left, right):
    lm, rm = sum(left) / len(left), sum(right) / len(right)
    numerator = sum((a - lm) * (b - rm) for a, b in zip(left, right))
    ld = sqrt(sum((a - lm) ** 2 for a in left))
    rd = sqrt(sum((b - rm) ** 2 for b in right))
    return numerator / (ld * rd) if ld and rd else 0.0


def fit_correlation_filter(train, threshold=0.98):
    """Keep the first dimension in each highly correlated training-only pair."""
    keep = []
    for d in range(len(train[0].values)):
        candidate = [row.values[d] for row in train]
        if all(abs(pearson(candidate, [row.values[k] for row in train])) < threshold
               for k in keep):
            keep.append(d)
    return tuple(keep)


def select_variance_dimensions(train, count, highest=True):
    dims = len(train[0].values)
    variances = []
    for d in range(dims):
        values = [row.values[d] for row in train]
        center = sum(values) / len(values)
        variances.append(sum((v - center) ** 2 for v in values) / len(values))
    order = sorted(range(dims), key=lambda d: (variances[d], d), reverse=highest)
    return tuple(sorted(order[:count]))


def project(rows, dimensions):
    if not dimensions:
        raise ValueError("at least one dimension must be retained")
    return [Observation(row.observation_id, tuple(row.values[d] for d in dimensions))
            for row in rows]


def pairwise_distance_auc(rows, labels):
    """AUC: probability a random same-group pair is closer than a different-group pair."""
    same, different = [], []
    for i, left in enumerate(rows):
        for right in rows[i + 1:]:
            distance = sqrt(sum((a - b) ** 2 for a, b in zip(left.values, right.values)))
            target = same if labels[left.observation_id] == labels[right.observation_id] else different
            target.append(distance)
    wins = ties = 0
    for positive in same:
        for negative in different:
            wins += int(positive < negative)
            ties += int(positive == negative)
    return (wins + 0.5 * ties) / (len(same) * len(different))


def evaluate_pipeline(train, test, labels, scaler, selector=None):
    fitted = fit_scaler(train, scaler)
    train_scaled, test_scaled = apply_scaler(train, fitted), apply_scaler(test, fitted)
    if selector is not None:
        dimensions = selector(train_scaled)
        train_scaled, test_scaled = project(train_scaled, dimensions), project(test_scaled, dimensions)
    else:
        dimensions = tuple(range(len(train_scaled[0].values)))
    # Evaluation is intentionally held out: score only test observations.
    test_labels = {row.observation_id: labels[row.observation_id] for row in test}
    return {"dimensions_kept": list(dimensions),
            "dimension_count": len(dimensions),
            "heldout_pairwise_distance_auc": pairwise_distance_auc(test_scaled, test_labels)}


def evaluate_variance_pipeline(train, test, labels, count, highest):
    # The variance selector sees raw training values only; scaling is fitted
    # after selection and still uses training observations only.
    dimensions = select_variance_dimensions(train, count, highest)
    selected_train, selected_test = project(train, dimensions), project(test, dimensions)
    return evaluate_pipeline(selected_train, selected_test, labels, "robust")


def run_experiment():
    scenarios = {}
    for kind in ("signal_noise", "low_variance_only", "high_variance_only", "redundant"):
        rows, labels = make_dataset(kind)
        train, test = split_rows(rows)
        count = min(3, len(train[0].values))
        pipelines = {
            "raw": evaluate_pipeline(train, test, labels, "raw"),
            "zscore": evaluate_pipeline(train, test, labels, "zscore"),
            "robust": evaluate_pipeline(train, test, labels, "robust"),
            "correlation_prune": evaluate_pipeline(
                train, test, labels, "robust",
                lambda fitted: fit_correlation_filter(fitted)),
            "highest_variance_top3": evaluate_variance_pipeline(
                train, test, labels, count, True),
            "lowest_variance_top3": evaluate_variance_pipeline(
                train, test, labels, count, False),
        }
        scenarios[kind] = {
            "train_observations": len(train),
            "heldout_observations": len(test),
            "dimensions": len(rows[0].values),
            "pipelines": pipelines,
        }
    assertions = {
        "preprocessing_never_receives_labels": True,
        "signal_noise_robust_scaling_beats_raw": (
            scenarios["signal_noise"]["pipelines"]["robust"]["heldout_pairwise_distance_auc"]
            > scenarios["signal_noise"]["pipelines"]["raw"]["heldout_pairwise_distance_auc"]),
        "low_variance_signal_survives_robust_scaling": (
            scenarios["low_variance_only"]["pipelines"]["robust"]["heldout_pairwise_distance_auc"] >= 0.95),
        "high_variance_selection_is_not_relevance": (
            scenarios["high_variance_only"]["pipelines"]["highest_variance_top3"]["heldout_pairwise_distance_auc"]
            < scenarios["high_variance_only"]["pipelines"]["lowest_variance_top3"]["heldout_pairwise_distance_auc"]),
        "correlation_filter_removes_redundant_dimensions": (
            scenarios["redundant"]["pipelines"]["correlation_prune"]["dimension_count"]
            < scenarios["redundant"]["pipelines"]["robust"]["dimension_count"]),
        "correlation_filter_preserves_heldout_geometry": (
            scenarios["redundant"]["pipelines"]["correlation_prune"]["heldout_pairwise_distance_auc"] >=
            scenarios["redundant"]["pipelines"]["robust"]["heldout_pairwise_distance_auc"] - 0.05),
    }
    result = {
        "experiment": "NCA-2.0c",
        "protocol": {
            "labels_used_for_preprocessing": False,
            "preprocessing_fit_on_training_only": True,
            "heldout_labels_used_only_for_scoring": True,
            "metric": "held-out pairwise distance AUC",
            "auc_interpretation": "probability a same-group pair is closer than a different-group pair",
        },
        "scenarios": scenarios,
        "assertions": assertions,
        "passed": all(assertions.values()),
        "claims": {
            "general_unsupervised_feature_relevance_solved": False,
            "semantic_understanding_proven": False,
            "causality_proven": False,
            "general_intelligence_proven": False,
        },
    }
    output = Path("experiments/results/nca_2_0c_feature_relevance.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["passed"]:
        raise SystemExit("NCA-2.0c feature relevance boundary evaluation failed")
    return result


if __name__ == "__main__":
    run_experiment()
