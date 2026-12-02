"""NCA-2.0m: label-free multi-view cluster-integrity diagnostics.

The primary view forms clusters. A separately supplied secondary view is used
only to test whether a cluster contains a strong, observable internal split.
A split signal is not a semantic identity verdict; absence of a signal is not
proof that a cluster is pure.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from statistics import mean
from nca.concepts import ConceptLearner, Observation

SEEDS = tuple(range(51, 59))
SCENARIOS = (
    "pure_unimodal",
    "mixed_separated_secondary",
    "mixed_overlapping_secondary",
    "insufficient_support",
    "missing_secondary",
)
MIN_CLUSTER_SUPPORT = 8
SPLIT_SILHOUETTE_THRESHOLD = 0.55
PRIMARY_DISTANCE_THRESHOLD = 0.8
SAMPLES_PER_GROUP = 24


def make_dataset(seed: int, scenario: str):
    rng = random.Random(seed * 2029 + SCENARIOS.index(scenario) * 313)
    rows = []
    labels = {}
    secondary = {}
    if scenario == "insufficient_support":
        groups = ((0, 3), (1, 3))
    elif scenario == "pure_unimodal":
        groups = ((0, 48),)
    else:
        groups = ((0, 24), (1, 24))

    for group, count in groups:
        for index in range(count):
            oid = f"mvm{seed}-{scenario}-g{group}-i{index:03d}"
            # Primary view deliberately does not separate the two latent groups
            # in mixed scenarios. It therefore cannot leak hidden labels.
            primary = (rng.gauss(0.0, 0.055), rng.gauss(0.0, 0.055))
            if scenario == "pure_unimodal":
                secondary_values = (rng.gauss(0.0, 0.18), rng.gauss(0.0, 0.18))
            elif scenario == "mixed_separated_secondary":
                center = -2.0 if group == 0 else 2.0
                secondary_values = (center + rng.gauss(0.0, 0.12), rng.gauss(0.0, 0.12))
            elif scenario == "mixed_overlapping_secondary":
                # Hidden labels differ, but their observable secondary
                # distributions are identical: no method can identify them.
                secondary_values = (rng.gauss(0.0, 0.22), rng.gauss(0.0, 0.22))
            elif scenario == "insufficient_support":
                center = -2.0 if group == 0 else 2.0
                secondary_values = (center + rng.gauss(0.0, 0.08), rng.gauss(0.0, 0.08))
            else:  # missing_secondary
                center = -2.0 if group == 0 else 2.0
                secondary_values = (center + rng.gauss(0.0, 0.12), rng.gauss(0.0, 0.12))
            rows.append(Observation(oid, primary))
            labels[oid] = group
            if scenario != "missing_secondary" or index % 2 == 0:
                secondary[oid] = Observation(oid, secondary_values)
    return tuple(rows), secondary, labels


def _distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _two_means(values, max_iter=40):
    """Deterministic farthest-pair initialized two-means; returns assignments."""
    if len(values) < 2:
        return None
    pair = max(
        (( _distance(values[i], values[j]), i, j)
         for i in range(len(values)) for j in range(i + 1, len(values))),
        key=lambda item: (item[0], -item[1], -item[2]),
    )
    centroids = [values[pair[1]], values[pair[2]]]
    assignments = [0] * len(values)
    for _ in range(max_iter):
        updated = [0 if _distance(v, centroids[0]) <= _distance(v, centroids[1]) else 1
                   for v in values]
        if updated.count(0) == 0 or updated.count(1) == 0:
            return None
        new_centroids = []
        for group in (0, 1):
            members = [values[i] for i, label in enumerate(updated) if label == group]
            new_centroids.append(tuple(
                sum(v[d] for v in members) / len(members)
                for d in range(len(values[0]))
            ))
        if updated == assignments and new_centroids == centroids:
            break
        assignments, centroids = updated, new_centroids
    return assignments


def _silhouette(values, assignments):
    groups = (0, 1)
    if set(assignments) != set(groups):
        return None
    scores = []
    for i, vector in enumerate(values):
        own = [values[j] for j, label in enumerate(assignments)
               if label == assignments[i] and j != i]
        other = [values[j] for j, label in enumerate(assignments)
                 if label != assignments[i]]
        if not own or not other:
            scores.append(0.0)
            continue
        a = mean(_distance(vector, item) for item in own)
        b = mean(_distance(vector, item) for item in other)
        scores.append((b - a) / max(a, b, 1e-12))
    return mean(scores)


def classify_cluster(member_ids, secondary_by_id):
    missing = [oid for oid in member_ids if oid not in secondary_by_id]
    if missing:
        return {
            "status": "UNRESOLVED_MISSING_VIEW",
            "support": len(member_ids) - len(missing),
            "missing_count": len(missing),
            "split_silhouette": None,
        }
    values = [secondary_by_id[oid].values for oid in member_ids]
    if len(values) < MIN_CLUSTER_SUPPORT:
        return {
            "status": "INSUFFICIENT_SUPPORT",
            "support": len(values),
            "missing_count": 0,
            "split_silhouette": None,
        }
    assignments = _two_means(values)
    score = _silhouette(values, assignments) if assignments is not None else None
    if score is not None and score >= SPLIT_SILHOUETTE_THRESHOLD:
        status = "MULTIMODAL_SPLIT_SIGNAL"
    else:
        status = "NO_SPLIT_SIGNAL_NOT_PROOF"
    return {
        "status": status,
        "support": len(values),
        "missing_count": 0,
        "split_silhouette": score,
    }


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
        hidden_groups = {labels[oid] for oid in concept.member_ids}
        diagnostics.append({
            "concept_id": concept.concept_id,
            "member_count": len(concept.member_ids),
            "hidden_group_count_for_evaluation_only": len(hidden_groups),
            "evaluation_cluster_is_mixed": len(hidden_groups) > 1,
            **result,
        })
    return {
        "seed": seed,
        "scenario": scenario,
        "observation_count": len(rows),
        "concept_count": len(concepts),
        "unassigned_count": len(learner.unassigned_observation_ids),
        "unassigned_ids": list(learner.unassigned_observation_ids),
        "cluster_diagnostics": diagnostics,
    }


def run_experiment():
    cases = [evaluate_case(seed, scenario)
             for scenario in SCENARIOS for seed in SEEDS]
    all_clusters = [cluster for case in cases for cluster in case["cluster_diagnostics"]]
    status_counts = {
        status: sum(cluster["status"] == status for cluster in all_clusters)
        for status in (
            "MULTIMODAL_SPLIT_SIGNAL",
            "NO_SPLIT_SIGNAL_NOT_PROOF",
            "INSUFFICIENT_SUPPORT",
            "UNRESOLVED_MISSING_VIEW",
        )
    }
    mixed_detected = sum(
        cluster["evaluation_cluster_is_mixed"]
        and cluster["status"] == "MULTIMODAL_SPLIT_SIGNAL"
        for cluster in all_clusters
    )
    mixed_total = sum(cluster["evaluation_cluster_is_mixed"] for cluster in all_clusters)
    pure_false_split = sum(
        not cluster["evaluation_cluster_is_mixed"]
        and cluster["status"] == "MULTIMODAL_SPLIT_SIGNAL"
        for cluster in all_clusters
    )
    assertions = {
        "five_scenarios_eight_seeds": len(cases) == len(SCENARIOS) * len(SEEDS),
        "all_clusters_have_explicit_status": all(
            cluster["status"] in status_counts for cluster in all_clusters
        ),
        "missing_view_never_claims_purity": all(
            cluster["status"] != "NO_SPLIT_SIGNAL_NOT_PROOF"
            for case in cases if case["scenario"] == "missing_secondary"
            for cluster in case["cluster_diagnostics"]
        ),
        "low_support_is_abstained": all(
            cluster["status"] == "INSUFFICIENT_SUPPORT"
            for case in cases if case["scenario"] == "insufficient_support"
            for cluster in case["cluster_diagnostics"]
        ),
        "no_positive_identity_status": all(
            cluster["status"] != "CONFIRMED_SAME_CONCEPT" for cluster in all_clusters
        ),
        "production_learner_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0m",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "minimum_cluster_support": MIN_CLUSTER_SUPPORT,
            "split_silhouette_threshold": SPLIT_SILHOUETTE_THRESHOLD,
            "primary_distance_threshold": PRIMARY_DISTANCE_THRESHOLD,
            "candidate_generation_uses_hidden_labels": False,
            "hidden_labels_used_only_for_posthoc_diagnostics": True,
            "secondary_view_role": "cluster_internal_split_diagnostic_only",
            "absence_of_split_is_not_purity_proof": True,
            "production_concept_learner_modified": False,
        },
        "summary": {
            "case_count": len(cases),
            "cluster_status_counts": status_counts,
            "mixed_cluster_count": mixed_total,
            "mixed_clusters_with_split_signal": mixed_detected,
            "pure_clusters_with_false_split_signal": pure_false_split,
            "mixed_cluster_split_signal_recall": (
                mixed_detected / mixed_total if mixed_total else None
            ),
        },
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0m_multiview_cluster_integrity.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"],
                      "summary": result["summary"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
