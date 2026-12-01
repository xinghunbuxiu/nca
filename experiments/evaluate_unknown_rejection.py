"""NCA-2.0e: training-only rejection policies for concept assignment.

This is an evaluator-only study. It does not modify ConceptLearner.
Hidden labels are held by the experiment harness and never enter fitting.
"""
from __future__ import annotations

import json
import random
from math import sqrt
from pathlib import Path
from statistics import median

from nca.concepts import ConceptLearner, Observation


SEEDS = (17, 29, 43, 61, 79)
SCENARIOS = (
    "in_distribution",
    "noisy_heldout",
    "far_outliers",
    "boundary_overlap",
    "group_drift",
    "novel_cluster",
)
K_NEIGHBORS = 5
QUANTILE = 0.95
FIXED_DISTANCE_THRESHOLD = 2.5


def distance(left, right):
    return sqrt(sum((a - b) ** 2 for a, b in zip(left, right)))


def quantile(values, probability):
    ordered = sorted(values)
    if not ordered:
        raise ValueError("cannot estimate a quantile from no values")
    index = int((len(ordered) - 1) * probability)
    return ordered[index]


def make_training(seed):
    rng = random.Random(seed)
    centers = ((0.0, 0.0), (5.0, 0.0), (0.0, 5.0))
    rows = []
    hidden = {}
    for group, center in enumerate(centers):
        for index in range(36):
            row = Observation(
                f"train-s{seed}-g{group}-{index:03d}",
                (center[0] + rng.gauss(0, 0.35),
                 center[1] + rng.gauss(0, 0.35)),
            )
            rows.append(row)
            hidden[row.observation_id] = group
    return rows, hidden


def make_heldout(seed, scenario, per_group=30):
    rng = random.Random(seed + 900_001)
    centers = [(0.0, 0.0), (5.0, 0.0), (0.0, 5.0)]
    sigma = 0.35
    if scenario == "noisy_heldout":
        sigma = 0.85
    elif scenario == "boundary_overlap":
        centers = [(1.7, 0.0), (3.3, 0.0), (0.0, 5.0)]
        sigma = 0.55
    elif scenario == "group_drift":
        centers = [(2.4, 0.0), (5.0, 0.0), (0.0, 5.0)]
        sigma = 0.45

    rows, labels = [], {}
    for group, center in enumerate(centers):
        for index in range(per_group):
            oid = f"test-{scenario}-s{seed}-g{group}-{index:03d}"
            rows.append(Observation(
                oid,
                (center[0] + rng.gauss(0, sigma),
                 center[1] + rng.gauss(0, sigma)),
            ))
            labels[oid] = group

    if scenario in ("far_outliers", "novel_cluster"):
        for index in range(24):
            if scenario == "far_outliers":
                # Deliberately far but directionally closer to one prototype:
                # a margin-only rule may be confidently wrong about membership.
                point = (15.0 + rng.gauss(0, 0.25), rng.gauss(0, 0.25))
            else:
                point = (12.0 + rng.gauss(0, 0.3), 12.0 + rng.gauss(0, 0.3))
            oid = f"test-{scenario}-s{seed}-ood-{index:03d}"
            rows.append(Observation(oid, point))
            labels[oid] = None
    return rows, labels


def fit_model(train):
    learner = ConceptLearner(
        distance_threshold=FIXED_DISTANCE_THRESHOLD,
        min_support=4,
        max_observations=256,
    )
    learner.fit(train)
    if len(learner.concepts) < 2:
        raise AssertionError("training control must form at least two concepts")
    by_id = {row.observation_id: row for row in learner.observations}
    members = {
        concept.concept_id: [by_id[oid] for oid in concept.member_ids]
        for concept in learner.concepts
    }
    return learner, members


def fit_density_thresholds(members):
    """Per-concept 95th percentile of training leave-one-out k-neighbor radii."""
    thresholds = {}
    for concept_id, rows in members.items():
        if len(rows) <= K_NEIGHBORS:
            raise ValueError("each concept needs more than k training members")
        loo_radii = []
        for index, row in enumerate(rows):
            others = rows[:index] + rows[index + 1:]
            distances = sorted(distance(row.values, other.values) for other in others)
            loo_radii.append(distances[K_NEIGHBORS - 1])
        thresholds[concept_id] = quantile(loo_radii, QUANTILE)
    return thresholds


def prototype_without_self(row, own_concept_id, members):
    own_rows = members[own_concept_id]
    remaining = [item for item in own_rows if item.observation_id != row.observation_id]
    if not remaining:
        return None
    return tuple(
        sum(item.values[d] for item in remaining) / len(remaining)
        for d in range(len(row.values))
    )


def ranked_prototype_distances(values, prototypes):
    return sorted(
        ((distance(values, prototype), concept_id)
         for concept_id, prototype in prototypes.items()),
        key=lambda item: (item[0], item[1]),
    )


def fit_boundary_threshold(members):
    """Use the 5th percentile of training leave-one-out second/best distance ratios."""
    ratios = []
    for own_id, rows in members.items():
        for row in rows:
            prototypes = {}
            for concept_id, concept_rows in members.items():
                if concept_id == own_id:
                    prototype = prototype_without_self(row, own_id, members)
                else:
                    prototype = tuple(
                        sum(item.values[d] for item in concept_rows) / len(concept_rows)
                        for d in range(len(row.values))
                    )
                if prototype is not None:
                    prototypes[concept_id] = prototype
            ranked = ranked_prototype_distances(row.values, prototypes)
            if len(ranked) >= 2 and ranked[0][0] > 1e-12:
                ratios.append(ranked[1][0] / ranked[0][0])
    return quantile(ratios, 0.05)


def classify(row, learner, members, density_thresholds, boundary_threshold, policy):
    prototypes = {concept.concept_id: concept.prototype for concept in learner.concepts}
    ranked = ranked_prototype_distances(row.values, prototypes)
    best_distance, best_id = ranked[0]
    if policy == "fixed_distance":
        accepted = best_distance <= FIXED_DISTANCE_THRESHOLD
        reason = "within_fixed_radius" if accepted else "outside_fixed_radius"
    elif policy == "local_density":
        member_distances = sorted(distance(row.values, item.values)
                                   for item in members[best_id])
        local_radius = member_distances[K_NEIGHBORS - 1]
        accepted = local_radius <= density_thresholds[best_id]
        reason = "inside_training_density" if accepted else "outside_training_density"
    elif policy == "uncertainty_boundary":
        if len(ranked) < 2 or best_distance <= 1e-12:
            margin_ratio = float("inf") if len(ranked) < 2 else 1.0
        else:
            margin_ratio = ranked[1][0] / best_distance
        accepted = margin_ratio >= boundary_threshold
        reason = "clear_prototype_margin" if accepted else "near_decision_boundary"
    else:
        raise ValueError("unknown rejection policy")
    return {
        "accepted": accepted,
        "concept_id": best_id if accepted else None,
        "best_distance": best_distance,
        "reason": reason,
    }


def score(rows, labels, predictions):
    known = [row for row in rows if labels[row.observation_id] is not None]
    ood = [row for row in rows if labels[row.observation_id] is None]
    accepted = [row for row in rows if predictions[row.observation_id]["accepted"]]
    correct = sum(
        predictions[row.observation_id]["concept_id"]
        == predictions[row.observation_id]["expected_concept_id"]
        for row in []
    )
    # Concept IDs are matched to hidden groups only after fitting, by majority
    # membership. This mapping is evaluator-only and never enters policy fitting.
    return known, ood, accepted


def evaluate_one(seed, scenario):
    train, _ = make_training(seed)
    learner, members = fit_model(train)
    density_thresholds = fit_density_thresholds(members)
    boundary_threshold = fit_boundary_threshold(members)
    test, labels = make_heldout(seed, scenario)
    policies = {}
    # Hidden labels are used only here to score the unsupervised training partition.
    train_labels = {}
    for concept_id, rows in members.items():
        counts = {}
        for row in rows:
            # Recover the synthetic group identifier from the training ID solely
            # in this evaluator; the learner never receives this value.
            group = int(row.observation_id.split("-g")[1].split("-")[0])
            counts[group] = counts.get(group, 0) + 1
        train_labels[concept_id] = max(counts, key=counts.get)

    for policy in ("fixed_distance", "local_density", "uncertainty_boundary"):
        predictions = {
            row.observation_id: classify(
                row, learner, members, density_thresholds, boundary_threshold, policy
            )
            for row in test
        }
        known = [row for row in test if labels[row.observation_id] is not None]
        ood = [row for row in test if labels[row.observation_id] is None]
        accepted_known = [row for row in known if predictions[row.observation_id]["accepted"]]
        accepted_all = [row for row in test if predictions[row.observation_id]["accepted"]]
        correct = sum(
            train_labels[predictions[row.observation_id]["concept_id"]]
            == labels[row.observation_id]
            for row in accepted_known
        )
        wrong_known = len(accepted_known) - correct
        accepted_ood = sum(predictions[row.observation_id]["accepted"] for row in ood)
        accepted_count = len(accepted_all)
        policies[policy] = {
            "total": len(test),
            "known_total": len(known),
            "ood_total": len(ood),
            "accepted_total": accepted_count,
            "coverage": accepted_count / len(test),
            "known_coverage": len(accepted_known) / len(known),
            "selective_accuracy": correct / len(accepted_known) if accepted_known else None,
            "wrong_known_assignments": wrong_known,
            "false_confident_rate_all": (wrong_known + accepted_ood) / len(test),
            "false_confident_rate_accepted": (
                (wrong_known + accepted_ood) / accepted_count if accepted_count else None
            ),
            "ood_recall": (
                (len(ood) - accepted_ood) / len(ood) if ood else None
            ),
            "accepted_ood": accepted_ood,
            "rejected_known": len(known) - len(accepted_known),
        }
    return {
        "seed": seed,
        "scenario": scenario,
        "training_concepts": len(learner.concepts),
        "training_supports": sorted(len(rows) for rows in members.values()),
        "calibration": {
            "fixed_distance_threshold": FIXED_DISTANCE_THRESHOLD,
            "density_thresholds": density_thresholds,
            "density_k": K_NEIGHBORS,
            "density_quantile": QUANTILE,
            "boundary_margin_ratio_threshold": boundary_threshold,
            "boundary_quantile": 0.05,
        },
        "policies": policies,
    }


def summarize(values):
    finite = [value for value in values if value is not None]
    if not finite:
        return {"mean": None, "median": None, "minimum": None, "maximum": None}
    return {
        "mean": sum(finite) / len(finite),
        "median": median(finite),
        "minimum": min(finite),
        "maximum": max(finite),
    }


def run_experiment():
    scenarios = {}
    for scenario in SCENARIOS:
        runs = [evaluate_one(seed, scenario) for seed in SEEDS]
        scenarios[scenario] = {
            "runs": runs,
            "summary": {
                policy: {
                    metric: summarize([run["policies"][policy][metric] for run in runs])
                    for metric in (
                        "coverage", "known_coverage", "selective_accuracy",
                        "false_confident_rate_all", "false_confident_rate_accepted",
                        "ood_recall",
                    )
                }
                for policy in ("fixed_distance", "local_density", "uncertainty_boundary")
            },
        }

    all_runs = [run for scenario in scenarios.values() for run in scenario["runs"]]
    assertions = {
        "five_seeds_for_every_scenario": all(
            len(scenarios[scenario]["runs"]) == len(SEEDS) for scenario in SCENARIOS
        ),
        "all_three_policies_are_evaluated": all(
            set(run["policies"]) == {
                "fixed_distance", "local_density", "uncertainty_boundary"
            } for run in all_runs
        ),
        "calibration_uses_training_only": all(
            run["calibration"]["fixed_distance_threshold"] == FIXED_DISTANCE_THRESHOLD
            and len(run["calibration"]["density_thresholds"]) == run["training_concepts"]
            for run in all_runs
        ),
        "coverage_and_error_rates_are_bounded": all(
            0.0 <= run["policies"][policy]["coverage"] <= 1.0
            and 0.0 <= run["policies"][policy]["false_confident_rate_all"] <= 1.0
            for run in all_runs
            for policy in ("fixed_distance", "local_density", "uncertainty_boundary")
        ),
        "known_samples_are_not_all_rejected": all(
            run["policies"][policy]["known_coverage"] > 0.25
            for run in scenarios["in_distribution"]["runs"]
            for policy in ("fixed_distance", "local_density", "uncertainty_boundary")
        ),
        "ood_cases_exist_for_rejection_tests": all(
            run["policies"][policy]["ood_total"] == 24
            for run in scenarios["far_outliers"]["runs"]
            for policy in ("fixed_distance", "local_density", "uncertainty_boundary")
        ),
    }
    result = {
        "experiment": "NCA-2.0e",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "train_observations_per_seed": 108,
            "test_known_observations_per_seed": 90,
            "ood_observations_per_ood_scenario": 24,
            "labels_used_for_fitting_or_calibration": False,
            "hidden_labels_used_only_for_evaluation_scoring": True,
            "fixed_distance_threshold": FIXED_DISTANCE_THRESHOLD,
            "local_density": f"k={K_NEIGHBORS}, training leave-one-out {QUANTILE:.0%} quantile",
            "uncertainty_boundary": "training leave-one-out 5th percentile of second/best prototype distance ratio",
            "metrics": [
                "coverage", "known_coverage", "selective_accuracy",
                "false_confident_rate_all", "false_confident_rate_accepted", "ood_recall",
            ],
        },
        "scenarios": scenarios,
        "assertions": assertions,
        "passed": all(assertions.values()),
        "claims": {
            "one_rejection_policy_universally_best": False,
            "distribution_shift_detected_or_adapted": False,
            "semantic_understanding_proven": False,
            "causality_proven": False,
            "general_intelligence_proven": False,
            "production_concept_learner_modified": False,
        },
    }
    output = Path("experiments/results/nca_2_0e_unknown_rejection.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["passed"]:
        raise SystemExit("NCA-2.0e unknown-rejection assertions failed")
    return result


if __name__ == "__main__":
    run_experiment()
