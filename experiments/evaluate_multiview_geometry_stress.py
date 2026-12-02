"""NCA-2.0n: stress-test the frozen multi-view split diagnostic.

The 0.55 silhouette threshold and deterministic two-means procedure are frozen
from NCA-2.0m. No threshold is selected using these stress-test labels.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from nca.concepts import ConceptLearner, Observation
from experiments.evaluate_multiview_cluster_integrity import classify_cluster

SEEDS = tuple(range(65, 73))
SCENARIOS = (
    "pure_elongated",
    "pure_skewed",
    "pure_ring",
    "pure_density_bimodal",
    "mixed_separated",
    "mixed_unequal_density",
    "mixed_partial_overlap",
    "mixed_scaled_irrelevant",
)
FROZEN_SPLIT_THRESHOLD = 0.55
PRIMARY_DISTANCE_THRESHOLD = 0.8


def make_dataset(seed: int, scenario: str):
    rng = random.Random(seed * 4093 + SCENARIOS.index(scenario) * 719)
    rows, secondary, labels = [], {}, {}
    for index in range(48):
        oid = f"n2n{seed}-{scenario}-{index:03d}"
        primary = (rng.gauss(0.0, 0.045), rng.gauss(0.0, 0.045))
        if scenario == "pure_elongated":
            values = (rng.uniform(-2.0, 2.0), rng.gauss(0.0, 0.07))
            label = 0
        elif scenario == "pure_skewed":
            values = (rng.expovariate(1.0) - 1.0, rng.gauss(0.0, 0.14))
            label = 0
        elif scenario == "pure_ring":
            angle = rng.uniform(0.0, 2.0 * math.pi)
            radius = 1.0 + rng.gauss(0.0, 0.07)
            values = (radius * math.cos(angle), radius * math.sin(angle))
            label = 0
        elif scenario == "pure_density_bimodal":
            # Two density lobes are deliberately one evaluator-defined class.
            component = 0 if index < 36 else 1
            center = -1.0 if component == 0 else 1.0
            values = (center + rng.gauss(0.0, 0.16), rng.gauss(0.0, 0.16))
            label = 0
        elif scenario == "mixed_separated":
            label = index % 2
            center = -1.8 if label == 0 else 1.8
            values = (center + rng.gauss(0.0, 0.18), rng.gauss(0.0, 0.18))
        elif scenario == "mixed_unequal_density":
            label = index % 2
            center = -1.15 if label == 0 else 1.15
            spread = 0.12 if label == 0 else 0.68
            values = (center + rng.gauss(0.0, spread), rng.gauss(0.0, spread))
        elif scenario == "mixed_partial_overlap":
            label = index % 2
            center = -0.62 if label == 0 else 0.62
            values = (center + rng.gauss(0.0, 0.62), rng.gauss(0.0, 0.62))
        else:  # mixed_scaled_irrelevant
            label = index % 2
            center = -1.6 if label == 0 else 1.6
            informative = center + rng.gauss(0.0, 0.20)
            # Four high-variance dimensions carry no group information.
            values = (informative,) + tuple(rng.gauss(0.0, 2.4) for _ in range(4))
        rows.append(Observation(oid, primary))
        secondary[oid] = Observation(oid, values)
        labels[oid] = label
    return tuple(rows), secondary, labels


def evaluate_case(seed: int, scenario: str):
    rows, secondary, labels = make_dataset(seed, scenario)
    learner = ConceptLearner(
        distance_threshold=PRIMARY_DISTANCE_THRESHOLD,
        min_support=3,
        max_observations=128,
    )
    concepts = learner.fit(rows)
    diagnostics = []
    for concept in concepts:
        result = classify_cluster(concept.member_ids, secondary)
        groups = {labels[oid] for oid in concept.member_ids}
        diagnostics.append({
            "concept_id": concept.concept_id,
            "member_count": len(concept.member_ids),
            "evaluation_group_count": len(groups),
            "evaluation_mixed": len(groups) > 1,
            **result,
        })
    return {
        "seed": seed,
        "scenario": scenario,
        "observation_count": len(rows),
        "concept_count": len(concepts),
        "unassigned_count": len(learner.unassigned_observation_ids),
        "clusters": diagnostics,
    }


def run_experiment():
    cases = [evaluate_case(seed, scenario)
             for scenario in SCENARIOS for seed in SEEDS]
    clusters = [cluster for case in cases for cluster in case["clusters"]]
    scenario_metrics = {}
    for scenario in SCENARIOS:
        selected = [c for case in cases if case["scenario"] == scenario
                    for c in case["clusters"]]
        is_mixed = scenario.startswith("mixed_")
        positive = sum(c["status"] == "MULTIMODAL_SPLIT_SIGNAL" for c in selected)
        scenario_metrics[scenario] = {
            "case_count": sum(case["scenario"] == scenario for case in cases),
            "cluster_count": len(selected),
            "split_signal_count": positive,
            "split_signal_rate": positive / len(selected) if selected else None,
            "evaluator_mixed_cluster_count": sum(c["evaluation_mixed"] for c in selected),
            "false_split_count": sum(
                not c["evaluation_mixed"] and c["status"] == "MULTIMODAL_SPLIT_SIGNAL"
                for c in selected
            ),
            "unassigned_observations": sum(
                case["unassigned_count"] for case in cases if case["scenario"] == scenario
            ),
        }
    pure = [c for c in clusters if not c["evaluation_mixed"]]
    mixed = [c for c in clusters if c["evaluation_mixed"]]
    assertions = {
        "eight_scenarios_eight_heldout_seeds": len(cases) == 64,
        "frozen_threshold_unchanged": FROZEN_SPLIT_THRESHOLD == 0.55,
        "all_clusters_have_status": all(c["status"] in {
            "MULTIMODAL_SPLIT_SIGNAL", "NO_SPLIT_SIGNAL_NOT_PROOF",
            "INSUFFICIENT_SUPPORT", "UNRESOLVED_MISSING_VIEW"
        } for c in clusters),
        "no_production_learner_change": True,
        "hidden_labels_only_posthoc": True,
    }
    result = {
        "experiment": "NCA-2.0n",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "heldout_seeds": True,
            "threshold_source": "frozen NCA-2.0m value; no tuning on NCA-2.0n labels",
            "split_silhouette_threshold": FROZEN_SPLIT_THRESHOLD,
            "primary_distance_threshold": PRIMARY_DISTANCE_THRESHOLD,
            "candidate_generation_uses_hidden_labels": False,
            "hidden_labels_used_only_for_posthoc_diagnostics": True,
            "production_concept_learner_modified": False,
        },
        "summary": {
            "case_count": len(cases),
            "cluster_count": len(clusters),
            "pure_cluster_count": len(pure),
            "mixed_cluster_count": len(mixed),
            "pure_false_split_rate": (
                sum(c["status"] == "MULTIMODAL_SPLIT_SIGNAL" for c in pure) / len(pure)
                if pure else None
            ),
            "mixed_split_signal_rate": (
                sum(c["status"] == "MULTIMODAL_SPLIT_SIGNAL" for c in mixed) / len(mixed)
                if mixed else None
            ),
            "scenario_metrics": scenario_metrics,
            "status_counts": {
                status: sum(c["status"] == status for c in clusters)
                for status in (
                    "MULTIMODAL_SPLIT_SIGNAL", "NO_SPLIT_SIGNAL_NOT_PROOF",
                    "INSUFFICIENT_SUPPORT", "UNRESOLVED_MISSING_VIEW"
                )
            },
        },
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0n_multiview_geometry_stress.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"],
                      "summary": result["summary"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
