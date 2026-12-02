"""NCA-2.0g: repeated training resampling and diverse OOD geometry."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from statistics import mean, median

from nca.concepts import Observation
from experiments.evaluate_unknown_rejection import (
    classify,
    fit_boundary_threshold,
    fit_density_thresholds,
    fit_model,
    make_training,
    ranked_prototype_distances,
)

SEEDS = (101, 211, 307, 401, 503, 601)
RESAMPLES = 8
TRAIN_FRACTION = 0.80
NOISE_LEVELS = {"clean": 0.35, "noisy": 0.70}
CENTERS = ((0.0, 0.0), (5.0, 0.0), (0.0, 5.0))
POLICIES = ("fixed_distance", "local_density", "uncertainty_boundary")
SCENARIOS = ("directional_ood", "radial_ood", "dense_novel_cluster", "ambiguous_boundary")


def make_evaluation(seed, sigma, scenario):
    rng = random.Random(seed + int(sigma * 1000) * 100_003 + 900_001)
    known = []
    for group, center in enumerate(CENTERS):
        if scenario == "ambiguous_boundary" and group in (0, 1):
            center = (2.5, 0.0)
            spread = 0.18
        else:
            spread = 0.35
        for index in range(30):
            row = Observation(
                f"eval-{scenario}-{seed}-g{group}-{index:03d}",
                (center[0] + rng.gauss(0, spread),
                 center[1] + rng.gauss(0, spread)),
            )
            known.append((row, group))

    ood = []
    if scenario == "directional_ood":
        for index in range(24):
            point = (15.0 + rng.gauss(0, 0.25), rng.gauss(0, 0.25))
            ood.append((Observation(f"eval-{scenario}-{seed}-ood-{index:03d}", point), None))
    elif scenario == "radial_ood":
        for index in range(24):
            angle = (2.0 * math.pi * index) / 24.0
            radius = 14.0 + rng.gauss(0, 0.2)
            point = (radius * math.cos(angle), radius * math.sin(angle))
            ood.append((Observation(f"eval-{scenario}-{seed}-ood-{index:03d}", point), None))
    elif scenario == "dense_novel_cluster":
        for index in range(24):
            point = (12.0 + rng.gauss(0, 0.25), 12.0 + rng.gauss(0, 0.25))
            ood.append((Observation(f"eval-{scenario}-{seed}-ood-{index:03d}", point), None))
    return known + ood


def nearest_concept_id(row, learner):
    ranked = ranked_prototype_distances(
        row.values,
        {concept.concept_id: concept.prototype for concept in learner.concepts},
    )
    return ranked[0][1]


def score_fit(rows, learner, members, density, margin, concept_group, policy):
    outcomes = {}
    known_total = accepted_known = correct_known = 0
    ood_total = accepted_ood = 0
    wrong_known = 0
    for row, label in rows:
        if label is None:
            ood_total += 1
        else:
            known_total += 1

        if policy == "local_density" and nearest_concept_id(row, learner) not in density:
            prediction = {"accepted": False, "concept_id": None}
        else:
            prediction = classify(row, learner, members, density, margin, policy)

        assigned_group = None
        if prediction["accepted"]:
            assigned_group = concept_group[prediction["concept_id"]]
            if label is None:
                accepted_ood += 1
            else:
                accepted_known += 1
                if assigned_group == label:
                    correct_known += 1
                else:
                    wrong_known += 1
        outcomes[row.observation_id] = assigned_group

    total = len(rows)
    accepted = accepted_known + accepted_ood
    return {
        "known_coverage": accepted_known / known_total if known_total else None,
        "ood_acceptance_rate": accepted_ood / ood_total if ood_total else None,
        "ood_recall": (ood_total - accepted_ood) / ood_total if ood_total else None,
        "selective_accuracy": correct_known / accepted_known if accepted_known else None,
        "false_confident_rate_all": (wrong_known + accepted_ood) / total if total else None,
        "accepted_known": accepted_known,
        "known_total": known_total,
        "accepted_ood": accepted_ood,
        "ood_total": ood_total,
        "outcomes": outcomes,
    }


def summarize(values):
    finite = [value for value in values if value is not None]
    if not finite:
        return {"mean": None, "median": None, "min": None, "max": None, "range": None}
    return {
        "mean": mean(finite),
        "median": median(finite),
        "min": min(finite),
        "max": max(finite),
        "range": max(finite) - min(finite),
    }


def outcome_instability(outcomes_by_id):
    disagreements = []
    for outcomes in outcomes_by_id.values():
        counts = {}
        for outcome in outcomes:
            counts[outcome] = counts.get(outcome, 0) + 1
        disagreements.append(1.0 - max(counts.values()) / len(outcomes))
    return mean(disagreements) if disagreements else 0.0


def evaluate_noise_condition(noise_name, sigma):
    scenario_runs = {scenario: [] for scenario in SCENARIOS}
    threshold_runs = []
    for seed in SEEDS:
        train, _ = make_training(seed)
        # Rebuild the same generated observations at the requested noise level.
        rng = random.Random(seed)
        noisy_train = []
        for group, center in enumerate(CENTERS):
            for index in range(36):
                noisy_train.append(Observation(
                    f"train-g{group}-{index:03d}",
                    (center[0] + rng.gauss(0, sigma),
                     center[1] + rng.gauss(0, sigma)),
                ))
        eval_sets = {
            scenario: make_evaluation(seed, sigma, scenario)
            for scenario in SCENARIOS
        }
        accumulated = {
            scenario: {policy: {} for policy in POLICIES}
            for scenario in SCENARIOS
        }

        for replicate in range(RESAMPLES):
            sample_rng = random.Random(seed * 10_007 + replicate * 97 + int(sigma * 1000))
            sample_size = int(len(noisy_train) * TRAIN_FRACTION)
            train_sample = sample_rng.sample(noisy_train, sample_size)
            learner, members = fit_model(train_sample)
            density_eligible = {cid: rows for cid, rows in members.items() if len(rows) > 5}
            density = fit_density_thresholds(density_eligible) if density_eligible else {}
            margin = fit_boundary_threshold(members)

            concept_group = {}
            for cid, rows in members.items():
                group_counts = {}
                for row in rows:
                    group = int(row.observation_id.split("-g")[1].split("-")[0])
                    group_counts[group] = group_counts.get(group, 0) + 1
                concept_group[cid] = max(group_counts, key=group_counts.get)

            threshold_runs.append({
                "noise": noise_name,
                "seed": seed,
                "replicate": replicate,
                "density_threshold_mean": mean(density.values()) if density else None,
                "density_uncalibrated_concepts": len(members) - len(density),
                "prototype_margin_threshold": margin,
                "concept_count": len(learner.concepts),
                "training_sample_size": sample_size,
            })

            for scenario, rows in eval_sets.items():
                for policy in POLICIES:
                    scored = score_fit(
                        rows, learner, members, density, margin, concept_group, policy
                    )
                    outcome_map = accumulated[scenario][policy]
                    for observation_id, outcome in scored.pop("outcomes").items():
                        outcome_map.setdefault(observation_id, []).append(outcome)
                    scenario_runs[scenario].append({
                        "seed": seed,
                        "replicate": replicate,
                        "policy": policy,
                        **scored,
                    })

    summaries = {}
    for scenario in SCENARIOS:
        summaries[scenario] = {}
        for policy in POLICIES:
            runs = [
                run for run in scenario_runs[scenario]
                if run["policy"] == policy
            ]
            summaries[scenario][policy] = {
                metric: summarize([run[metric] for run in runs])
                for metric in (
                    "known_coverage", "ood_acceptance_rate", "ood_recall",
                    "selective_accuracy", "false_confident_rate_all",
                )
            }
            summaries[scenario][policy]["outcome_instability"] = outcome_instability(
                accumulated[scenario][policy]
            )

    return {
        "noise_sigma": sigma,
        "base_seeds": list(SEEDS),
        "resamples_per_seed": RESAMPLES,
        "training_fraction": TRAIN_FRACTION,
        "fit_count": len(SEEDS) * RESAMPLES,
        "threshold_stability": {
            "density_threshold_mean": summarize([r["density_threshold_mean"] for r in threshold_runs]),
            "prototype_margin_threshold": summarize([r["prototype_margin_threshold"] for r in threshold_runs]),
            "density_uncalibrated_concepts_mean": mean(
                r["density_uncalibrated_concepts"] for r in threshold_runs
            ),
            "concept_count": summarize([r["concept_count"] for r in threshold_runs]),
        },
        "scenarios": summaries,
        "threshold_runs": threshold_runs,
    }


def run_experiment():
    conditions = {
        name: evaluate_noise_condition(name, sigma)
        for name, sigma in NOISE_LEVELS.items()
    }
    assertions = {
        "six_base_seeds_and_eight_resamples": all(
            item["fit_count"] == 48 and item["resamples_per_seed"] == 8
            for item in conditions.values()
        ),
        "both_noise_levels_evaluated": set(conditions) == {"clean", "noisy"},
        "all_four_geometries_evaluated": all(
            set(item["scenarios"]) == set(SCENARIOS) for item in conditions.values()
        ),
        "all_policies_report_stability_and_coverage": all(
            set(item["scenarios"][scenario]) == set(POLICIES)
            and all(
                "outcome_instability" in item["scenarios"][scenario][policy]
                and "known_coverage" in item["scenarios"][scenario][policy]
                for policy in POLICIES
            )
            for item in conditions.values()
            for scenario in SCENARIOS
        ),
        "calibration_thresholds_are_finite_when_available": all(
            item["threshold_stability"]["prototype_margin_threshold"]["min"] is not None
            and item["threshold_stability"]["prototype_margin_threshold"]["min"] >= 0
            for item in conditions.values()
        ),
    }
    result = {
        "experiment": "NCA-2.0g",
        "protocol": {
            "base_seeds": list(SEEDS),
            "resamples_per_seed": RESAMPLES,
            "training_fraction": TRAIN_FRACTION,
            "noise_levels": NOISE_LEVELS,
            "scenarios": list(SCENARIOS),
            "policies": list(POLICIES),
            "calibration_uses_training_only": True,
            "hidden_labels_used_only_for_post_fit_scoring": True,
            "resampling_is_unstratified": True,
            "production_concept_learner_modified": False,
        },
        "conditions": conditions,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0g_rejection_resampling_geometry.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
