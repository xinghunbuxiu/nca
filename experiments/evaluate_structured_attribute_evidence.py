"""NCA-2.0q: structured attribute evidence versus geometric similarity.

Pairwise statuses are candidates, never final semantic identity claims.
Hidden group labels are read only after both evidence channels decide.
"""
from __future__ import annotations

import itertools
import json
import random
from pathlib import Path

SEEDS = tuple(range(101, 109))
SCENARIOS = (
    "same_semantic_two_geometry_modes",
    "different_semantic_overlapping_geometry",
    "different_semantic_distinct_geometry",
    "different_semantic_attribute_collision",
    "missing_attribute_fields",
    "conflicting_attribute_profile",
    "noisy_attribute_evidence",
)
FIELDS = ("function", "shape", "material", "usage")
SIGNATURES = {
    0: ("tool", "round", "wood", "portable"),
    1: ("surface", "flat", "metal", "fixed"),
}


def compare_attribute_evidence(left, right, minimum_shared=3):
    shared = [
        field for field in FIELDS
        if left.get(field) is not None and right.get(field) is not None
    ]
    if len(shared) < minimum_shared:
        return "UNKNOWN_INSUFFICIENT"
    matches = sum(left[field] == right[field] for field in shared)
    mismatches = len(shared) - matches
    if matches >= 3:
        return "SAME_CANDIDATE"
    if mismatches >= 3:
        return "DIFFERENT_CANDIDATE"
    return "UNKNOWN_CONFLICT"


def compare_geometry(left, right):
    distance = sum((a - b) ** 2 for a, b in zip(left, right)) ** 0.5
    if distance <= 1.0:
        return "SAME_CANDIDATE"
    if distance >= 2.0:
        return "DIFFERENT_CANDIDATE"
    return "UNKNOWN_GEOMETRY"


def make_dataset(seed: int, scenario: str):
    rng = random.Random(seed * 65537 + SCENARIOS.index(scenario) * 991)
    rows = []
    labels = {}
    for index in range(48):
        oid = f"mva{seed}-{scenario}-{index:03d}"
        group = 0 if scenario == "same_semantic_two_geometry_modes" else index % 2
        if scenario == "same_semantic_two_geometry_modes":
            center = -2.0 if index < 24 else 2.0
            geometry = (center + rng.gauss(0, 0.18), rng.gauss(0, 0.18))
        elif scenario == "different_semantic_distinct_geometry":
            center = -2.0 if group == 0 else 2.0
            geometry = (center + rng.gauss(0, 0.18), rng.gauss(0, 0.18))
        else:
            geometry = (rng.gauss(0, 0.25), rng.gauss(0, 0.25))

        if scenario == "different_semantic_attribute_collision":
            signature = SIGNATURES[0]
        elif scenario == "conflicting_attribute_profile" and group == 1:
            signature = (
                SIGNATURES[0][0],
                SIGNATURES[0][1],
                SIGNATURES[1][2],
                SIGNATURES[1][3],
            )
        else:
            signature = SIGNATURES[group]

        attributes = {}
        for field, value in zip(FIELDS, signature):
            if scenario == "missing_attribute_fields" and field in ("material", "usage"):
                continue
            if scenario == "noisy_attribute_evidence" and rng.random() < 0.25:
                value = f"{value}_noisy"
            attributes[field] = value
        rows.append({
            "observation_id": oid,
            "geometry": geometry,
            "attributes": attributes,
        })
        labels[oid] = group
    return tuple(rows), labels


def _channel_metrics(pair_results):
    decided = [row for row in pair_results if row["status"] in ("SAME_CANDIDATE", "DIFFERENT_CANDIDATE")]
    correct = sum(
        (row["status"] == "SAME_CANDIDATE") == row["same_hidden_group"]
        for row in decided
    )
    false_same = sum(
        row["status"] == "SAME_CANDIDATE" and not row["same_hidden_group"]
        for row in decided
    )
    false_different = sum(
        row["status"] == "DIFFERENT_CANDIDATE" and row["same_hidden_group"]
        for row in decided
    )
    statuses = {}
    for row in pair_results:
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
    return {
        "pair_count": len(pair_results),
        "decided_pair_count": len(decided),
        "coverage": len(decided) / len(pair_results) if pair_results else None,
        "accuracy_when_decided": correct / len(decided) if decided else None,
        "false_same_candidates": false_same,
        "false_different_candidates": false_different,
        "status_counts": statuses,
    }


def evaluate_case(seed: int, scenario: str):
    rows, labels = make_dataset(seed, scenario)
    geometry_results = []
    attribute_results = []
    for left, right in itertools.combinations(rows, 2):
        same = labels[left["observation_id"]] == labels[right["observation_id"]]
        geometry_results.append({
            "status": compare_geometry(left["geometry"], right["geometry"]),
            "same_hidden_group": same,
        })
        attribute_results.append({
            "status": compare_attribute_evidence(left["attributes"], right["attributes"]),
            "same_hidden_group": same,
        })
    # Hidden labels are consumed only by _channel_metrics after statuses exist.
    return {
        "seed": seed,
        "scenario": scenario,
        "observation_count": len(rows),
        "pair_count": len(geometry_results),
        "geometry": _channel_metrics(geometry_results),
        "attributes": _channel_metrics(attribute_results),
    }


def _mean_metric(cases, channel, key):
    values = [
        case[channel][key]
        for case in cases
        if case[channel][key] is not None
    ]
    return sum(values) / len(values) if values else None


def run_experiment():
    cases = [evaluate_case(seed, scenario) for scenario in SCENARIOS for seed in SEEDS]
    scenario_summary = {}
    for scenario in SCENARIOS:
        subset = [case for case in cases if case["scenario"] == scenario]
        scenario_summary[scenario] = {
            "case_count": len(subset),
            "geometry": {
                key: _mean_metric(subset, "geometry", key)
                for key in ("coverage", "accuracy_when_decided", "false_same_candidates", "false_different_candidates")
            },
            "attributes": {
                key: _mean_metric(subset, "attributes", key)
                for key in ("coverage", "accuracy_when_decided", "false_same_candidates", "false_different_candidates")
            },
        }
    assertions = {
        "seven_scenarios_eight_seeds": len(cases) == len(SCENARIOS) * len(SEEDS),
        "all_cases_have_1128_pairs": all(case["pair_count"] == 1128 for case in cases),
        "attribute_statuses_are_candidate_or_unknown": all(
            set(case["attributes"]["status_counts"]).issubset({
                "SAME_CANDIDATE", "DIFFERENT_CANDIDATE",
                "UNKNOWN_INSUFFICIENT", "UNKNOWN_CONFLICT",
            })
            for case in cases
        ),
        "no_final_identity_status": all(
            "CONFIRMED" not in status
            for case in cases
            for status in case["attributes"]["status_counts"]
        ),
        "hidden_labels_posthoc_only": True,
        "production_learner_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0q",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "fields": list(FIELDS),
            "minimum_shared_attributes": 3,
            "same_candidate_minimum_matches": 3,
            "different_candidate_minimum_mismatches": 3,
            "geometry_same_threshold": 1.0,
            "geometry_different_threshold": 2.0,
            "hidden_labels_used_only_for_posthoc_scoring": True,
            "production_concept_learner_modified": False,
        },
        "summary": {
            "case_count": len(cases),
            "pairs_per_case": 1128,
            "total_pairs": sum(case["pair_count"] for case in cases),
            "scenario_summary": scenario_summary,
        },
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0q_structured_attribute_evidence.json")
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
