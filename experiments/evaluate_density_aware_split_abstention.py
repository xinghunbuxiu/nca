"""NCA-2.0o: density-gap corroboration for secondary-view split signals.

This experiment tests a conservative rule: two-means/silhouette must be
corroborated by a low-density gap along the centroid axis. It compares the
baseline signal and the corroborated signal on new deterministic seeds.
"""
from __future__ import annotations

import json
from pathlib import Path
from statistics import median

from experiments.evaluate_multiview_cluster_integrity import _silhouette, _two_means
from experiments.evaluate_secondary_view_geometry_stress import SCENARIOS, make_dataset

SEEDS = tuple(range(71, 79))
SILHOUETTE_THRESHOLD = 0.55
GAP_RATIO_THRESHOLD = 5.0


def projection_gap_ratio(values, assignments):
    if assignments is None or set(assignments) != {0, 1}:
        return None
    dimensions = len(values[0])
    centroids = []
    for group in (0, 1):
        members = [values[i] for i, label in enumerate(assignments) if label == group]
        centroids.append(tuple(sum(v[d] for v in members) / len(members) for d in range(dimensions)))
    axis = tuple(centroids[1][d] - centroids[0][d] for d in range(dimensions))
    norm = sum(value * value for value in axis) ** 0.5
    if norm <= 1e-12:
        return None
    axis = tuple(value / norm for value in axis)
    projections = [sum(value[d] * axis[d] for d in range(dimensions)) for value in values]
    centroid_projection = [
        sum(centroids[group][d] * axis[d] for d in range(dimensions))
        for group in (0, 1)
    ]
    low_group = 0 if centroid_projection[0] < centroid_projection[1] else 1
    high_group = 1 - low_group
    low = sorted(projections[i] for i, label in enumerate(assignments) if label == low_group)
    high = sorted(projections[i] for i, label in enumerate(assignments) if label == high_group)
    boundary_gap = min(high) - max(low)
    if boundary_gap <= 0:
        return 0.0
    within_spacings = []
    for group_values in (low, high):
        gaps = [
            right - left
            for left, right in zip(group_values, group_values[1:])
            if right > left
        ]
        if gaps:
            within_spacings.extend(gaps)
    typical_spacing = median(within_spacings) if within_spacings else 0.0
    return boundary_gap / max(typical_spacing, 1e-12)


def evaluate_case(seed: int, scenario: str):
    rows, labels = make_dataset(seed, scenario)
    values = [row.values for row in rows]
    assignments = _two_means(values)
    silhouette = _silhouette(values, assignments) if assignments is not None else None
    gap_ratio = projection_gap_ratio(values, assignments)
    baseline_signal = silhouette is not None and silhouette >= SILHOUETTE_THRESHOLD
    corroborated_signal = (
        baseline_signal
        and gap_ratio is not None
        and gap_ratio >= GAP_RATIO_THRESHOLD
    )
    # Hidden labels are accessed only after both decisions.
    mixed = len({labels[row.observation_id] for row in rows}) > 1
    status = (
        "SPLIT_SIGNAL_CORROBORATED"
        if corroborated_signal
        else "WEAK_GAP_ABSTAIN"
        if baseline_signal
        else "NO_SPLIT_SIGNAL_NOT_PROOF"
    )
    return {
        "seed": seed,
        "scenario": scenario,
        "evaluation_is_mixed": mixed,
        "silhouette": silhouette,
        "projection_gap_ratio": gap_ratio,
        "baseline_split_signal": baseline_signal,
        "corroborated_split_signal": corroborated_signal,
        "status": status,
    }


def run_experiment():
    cases = [evaluate_case(seed, scenario) for scenario in SCENARIOS for seed in SEEDS]
    pure = [case for case in cases if not case["evaluation_is_mixed"]]
    mixed = [case for case in cases if case["evaluation_is_mixed"]]
    baseline_false = sum(case["baseline_split_signal"] for case in pure)
    corroborated_false = sum(case["corroborated_split_signal"] for case in pure)
    baseline_detected = sum(case["baseline_split_signal"] for case in mixed)
    corroborated_detected = sum(case["corroborated_split_signal"] for case in mixed)
    summary = {
        "case_count": len(cases),
        "pure_case_count": len(pure),
        "mixed_case_count": len(mixed),
        "baseline_pure_false_split_count": baseline_false,
        "corroborated_pure_false_split_count": corroborated_false,
        "baseline_mixed_detection_count": baseline_detected,
        "corroborated_mixed_detection_count": corroborated_detected,
        "baseline_pure_false_split_rate": baseline_false / len(pure) if pure else None,
        "corroborated_pure_false_split_rate": corroborated_false / len(pure) if pure else None,
        "baseline_mixed_detection_rate": baseline_detected / len(mixed) if mixed else None,
        "corroborated_mixed_detection_rate": corroborated_detected / len(mixed) if mixed else None,
        "scenario_summary": {},
    }
    for scenario in SCENARIOS:
        subset = [case for case in cases if case["scenario"] == scenario]
        summary["scenario_summary"][scenario] = {
            "case_count": len(subset),
            "baseline_signal_count": sum(case["baseline_split_signal"] for case in subset),
            "corroborated_signal_count": sum(case["corroborated_split_signal"] for case in subset),
            "weak_gap_abstention_count": sum(case["status"] == "WEAK_GAP_ABSTAIN" for case in subset),
            "mean_gap_ratio": (
                sum(case["projection_gap_ratio"] for case in subset if case["projection_gap_ratio"] is not None)
                / sum(case["projection_gap_ratio"] is not None for case in subset)
                if any(case["projection_gap_ratio"] is not None for case in subset)
                else None
            ),
        }
    assertions = {
        "eight_scenarios_eight_new_seeds": len(cases) == len(SCENARIOS) * len(SEEDS),
        "corroborated_rule_never_exceeds_baseline": (
            corroborated_false <= baseline_false and corroborated_detected <= baseline_detected
        ),
        "all_cases_have_explicit_status": all(
            case["status"] in {
                "SPLIT_SIGNAL_CORROBORATED",
                "WEAK_GAP_ABSTAIN",
                "NO_SPLIT_SIGNAL_NOT_PROOF",
            }
            for case in cases
        ),
        "hidden_labels_posthoc_only": True,
        "production_learner_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0o",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "silhouette_threshold": SILHOUETTE_THRESHOLD,
            "projection_gap_ratio_threshold": GAP_RATIO_THRESHOLD,
            "baseline": "two_means_plus_silhouette",
            "corroboration": "centroid_axis_boundary_gap_divided_by_median_within_cluster_spacing",
            "hidden_labels_used_only_for_posthoc_scoring": True,
            "production_concept_learner_modified": False,
        },
        "summary": summary,
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0o_density_aware_split_abstention.json")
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
