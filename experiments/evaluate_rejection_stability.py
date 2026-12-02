"""NCA-2.0f: stability of training-calibrated UNKNOWN boundaries.

Evaluator-only: no production ConceptLearner changes. All thresholds are fitted
from unlabeled training observations; hidden group IDs are used only for scoring.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from statistics import median

from nca.concepts import ConceptLearner, Observation
from experiments.evaluate_unknown_rejection import (
    classify, fit_boundary_threshold, fit_density_thresholds,
)

SEEDS = (17, 29, 43, 61, 79)
CONDITIONS = {
    "small_balanced": ((12, 12, 12), 0.35),
    "medium_balanced": ((24, 24, 24), 0.35),
    "large_balanced": ((36, 36, 36), 0.35),
    "medium_noisy": ((24, 24, 24), 0.70),
    "imbalanced": ((36, 18, 9), 0.35),
}
CENTERS = ((0.0, 0.0), (5.0, 0.0), (0.0, 5.0))
POLICIES = ("fixed_distance", "local_density", "uncertainty_boundary")


def make_training(seed, counts, sigma):
    rng = random.Random(seed)
    rows = []
    for group, (center, count) in enumerate(zip(CENTERS, counts)):
        for index in range(count):
            rows.append(Observation(
                f"train-s{seed}-g{group}-{index:03d}",
                (center[0] + rng.gauss(0, sigma),
                 center[1] + rng.gauss(0, sigma)),
            ))
    return rows


def summarize(values):
    ordered = sorted(value for value in values if value is not None)
    if not ordered:
        return {"mean": None, "median": None, "min": None, "max": None, "range": None}
    mean = sum(ordered) / len(ordered)
    return {
        "mean": mean,
        "median": median(ordered),
        "min": ordered[0],
        "max": ordered[-1],
        "range": ordered[-1] - ordered[0],
    }


def evaluate_condition(name, counts, sigma):
    runs = []
    for seed in SEEDS:
        train = make_training(seed, counts, sigma)
        learner = ConceptLearner(distance_threshold=2.5, min_support=4, max_observations=256)
        learner.fit(train)
        by_id = {row.observation_id: row for row in learner.observations}
        members = {
            concept.concept_id: [by_id[oid] for oid in concept.member_ids]
            for concept in learner.concepts
        }
        density_eligible = {cid: rows for cid, rows in members.items() if len(rows) > 5}
        density = fit_density_thresholds(density_eligible) if density_eligible else {}
        margin = fit_boundary_threshold(members)
        prototypes = {concept.concept_id: concept.prototype for concept in learner.concepts}

        # Fixed, independently generated evaluation anchors; labels never enter calibration.
        rng = random.Random(seed + 700_001)
        known_points = []
        for group, center in enumerate(CENTERS):
            for index in range(30):
                known_points.append((Observation(
                    f"anchor-{seed}-{group}-{index}",
                    (center[0] + rng.gauss(0, 0.35),
                     center[1] + rng.gauss(0, 0.35)),
                ), group))
        ood_points = [
            (Observation(f"ood-{seed}-{i}", (15.0 + rng.gauss(0, .25), rng.gauss(0, .25))), None)
            for i in range(24)
        ]
        # Post-fit label mapping is used only to score concept assignments.
        concept_group = {}
        for cid, rows in members.items():
            counts_by_group = {}
            for row in rows:
                group = int(row.observation_id.split("-g")[1].split("-")[0])
                counts_by_group[group] = counts_by_group.get(group, 0) + 1
            concept_group[cid] = max(counts_by_group, key=counts_by_group.get)

        scores = {}
        for policy in POLICIES:
            accepted_known = accepted_ood = correct = 0
            for row, label in known_points + ood_points:
                if policy == "local_density":
                    ranked = sorted(
                        ((sum((a - b) ** 2 for a, b in zip(row.values, concept.prototype)) ** 0.5,
                          concept.concept_id)
                         for concept in learner.concepts),
                        key=lambda item: (item[0], item[1]),
                    )
                    best_id = ranked[0][1]
                    if best_id not in density:
                        prediction = {
                            "accepted": False,
                            "concept_id": None,
                            "reason": "insufficient_density_calibration_support",
                        }
                    else:
                        prediction = classify(row, learner, members, density, margin, policy)
                else:
                    prediction = classify(row, learner, members, density, margin, policy)
                if prediction["accepted"]:
                    if label is None:
                        accepted_ood += 1
                    else:
                        accepted_known += 1
                        correct += concept_group[prediction["concept_id"]] == label
            scores[policy] = {
                "known_coverage": accepted_known / len(known_points),
                "ood_acceptance_rate": accepted_ood / len(ood_points),
                "selective_accuracy": correct / accepted_known if accepted_known else None,
            }
        scores["calibration"] = {
            "density_threshold_mean": sum(density.values()) / len(density) if density else None,
            "density_threshold_min": min(density.values()) if density else None,
            "density_threshold_max": max(density.values()) if density else None,
            "density_calibrated_concepts": len(density),
            "density_uncalibrated_concepts": len(members) - len(density),
            "prototype_margin_threshold": margin,
            "concept_count": len(learner.concepts),
            "concept_supports": sorted(len(rows) for rows in members.values()),
        }
        runs.append({"seed": seed, "scores": scores})
    return {
        "training_counts_per_group": list(counts),
        "training_sigma": sigma,
        "runs": runs,
        "summary": {
            "density_threshold_mean": summarize([r["scores"]["calibration"]["density_threshold_mean"] for r in runs]),
            "prototype_margin_threshold": summarize([r["scores"]["calibration"]["prototype_margin_threshold"] for r in runs]),
            "known_coverage": {
                policy: summarize([r["scores"][policy]["known_coverage"] for r in runs])
                for policy in POLICIES
            },
            "ood_acceptance_rate": {
                policy: summarize([r["scores"][policy]["ood_acceptance_rate"] for r in runs])
                for policy in POLICIES
            },
        },
    }


def run_experiment():
    results = {name: evaluate_condition(name, *config) for name, config in CONDITIONS.items()}
    assertions = {
        "five_seeds_per_condition": all(len(item["runs"]) == 5 for item in results.values()),
        "training_sizes_and_imbalance_are_varied": len({
            tuple(item["training_counts_per_group"]) for item in results.values()
        }) >= 3,
        "noise_level_is_varied": len({item["training_sigma"] for item in results.values()}) >= 2,
        "all_policies_report_known_and_ood_coverage": all(
            set(item["summary"]["known_coverage"]) == set(POLICIES)
            and set(item["summary"]["ood_acceptance_rate"]) == set(POLICIES)
            for item in results.values()
        ),
        "threshold_ranges_are_nonnegative": all(
            item["summary"]["density_threshold_mean"]["range"] >= 0
            and item["summary"]["prototype_margin_threshold"]["range"] >= 0
            for item in results.values()
        ),
    }
    result = {
        "experiment": "NCA-2.0f",
        "protocol": {
            "seeds": list(SEEDS),
            "conditions": list(CONDITIONS),
            "policies": list(POLICIES),
            "calibration_uses_training_only": True,
            "hidden_labels_used_only_for_post_fit_scoring": True,
            "production_concept_learner_modified": False,
        },
        "conditions": results,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0f_rejection_stability.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
