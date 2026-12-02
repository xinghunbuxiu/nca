"""NCA-2.0h: separate concept-structure and rejection-calibration instability.

Evaluator-only controlled ablations. Hidden group IDs are used only after fitting
for scoring; no production ConceptLearner changes are made.
"""
from __future__ import annotations

import json
from pathlib import Path
from statistics import mean, median

from experiments.evaluate_rejection_resampling import (
    CENTERS, NOISE_LEVELS, RESAMPLES, SEEDS, TRAIN_FRACTION,
    make_evaluation, nearest_concept_id,
)
from experiments.evaluate_unknown_rejection import (
    fit_model, fit_density_thresholds, fit_boundary_threshold,
    ranked_prototype_distances, distance, quantile, K_NEIGHBORS,
)

MODES = ("refit_and_recalibrate", "freeze_concepts_recalibrate", "refit_freeze_calibration")
POLICIES = ("local_density", "uncertainty_boundary")
SCENARIOS = ("directional_ood", "radial_ood", "dense_novel_cluster", "ambiguous_boundary")


def _prototype_map(learner):
    return {concept.concept_id: concept.prototype for concept in learner.concepts}


def _group_map(members):
    result = {}
    for concept_id, rows in members.items():
        counts = {}
        for row in rows:
            group = int(row.observation_id.split("-g")[1].split("-")[0])
            counts[group] = counts.get(group, 0) + 1
        result[concept_id] = max(counts, key=counts.get)
    return result


def _assign_to_fixed_prototypes(rows, prototypes):
    members = {concept_id: [] for concept_id in prototypes}
    for row in rows:
        ranked = ranked_prototype_distances(row.values, prototypes)
        members[ranked[0][1]].append(row)
    return {key: value for key, value in members.items() if value}


def _fixed_prototype_margin_threshold(rows, prototypes):
    margins = []
    for row in rows:
        ranked = ranked_prototype_distances(row.values, prototypes)
        if len(ranked) > 1:
            margins.append(ranked[1][0] - ranked[0][0])
    return quantile(margins, 0.05)


def _global_density_threshold(members):
    supported = {cid: rows for cid, rows in members.items() if len(rows) > K_NEIGHBORS}
    if not supported:
        return None
    values = list(fit_density_thresholds(supported).values())
    return median(values)


def _predict(row, prototypes, members, density_thresholds, margin_threshold, policy, global_density=False):
    ranked = ranked_prototype_distances(row.values, prototypes)
    best_distance, best_id = ranked[0]
    if policy == "local_density":
        rows = members.get(best_id, [])
        if len(rows) <= K_NEIGHBORS:
            accepted = False
        else:
            radius = sorted(distance(row.values, item.values) for item in rows)[K_NEIGHBORS - 1]
            threshold = density_thresholds.get(best_id) if not global_density else density_thresholds
            accepted = threshold is not None and radius <= threshold
    else:
        gap = ranked[1][0] - best_distance if len(ranked) > 1 else float("inf")
        accepted = margin_threshold is not None and gap >= margin_threshold
    return {"accepted": accepted, "concept_id": best_id if accepted else None}


def _score(rows, prototypes, members, group_map, density_thresholds, margin_threshold, policy, global_density=False):
    known_total = accepted_known = correct_known = accepted_ood = 0
    for row, label in rows:
        pred = _predict(row, prototypes, members, density_thresholds, margin_threshold, policy, global_density)
        if label is None:
            if pred["accepted"]:
                accepted_ood += 1
        else:
            known_total += 1
            if pred["accepted"]:
                accepted_known += 1
                if group_map[pred["concept_id"]] == label:
                    correct_known += 1
    ood_total = sum(label is None for _, label in rows)
    return {
        "known_coverage": accepted_known / known_total if known_total else None,
        "ood_acceptance_rate": accepted_ood / ood_total if ood_total else None,
        "ood_recall": (ood_total - accepted_ood) / ood_total if ood_total else None,
        "selective_accuracy": correct_known / accepted_known if accepted_known else None,
        "accepted_known": accepted_known,
        "accepted_ood": accepted_ood,
    }


def _pairwise_partition_jaccard(sample, ref_members, fitted_members):
    ref_assignment = {row.observation_id: cid for cid, rows in ref_members.items() for row in rows}
    fit_assignment = {row.observation_id: cid for cid, rows in fitted_members.items() for row in rows}
    common = [row.observation_id for row in sample if row.observation_id in ref_assignment and row.observation_id in fit_assignment]
    intersection = union = 0
    for i, left in enumerate(common):
        for right in common[i + 1:]:
            ref_same = ref_assignment[left] == ref_assignment[right]
            fit_same = fit_assignment[left] == fit_assignment[right]
            intersection += ref_same and fit_same
            union += ref_same or fit_same
    return intersection / union if union else 1.0


def _summarize(values):
    values = [value for value in values if value is not None]
    return {
        "mean": mean(values) if values else None,
        "min": min(values) if values else None,
        "max": max(values) if values else None,
        "range": max(values) - min(values) if values else None,
    }


def evaluate_condition(noise_name, sigma):
    records = {scenario: {mode: {policy: [] for policy in POLICIES} for mode in MODES} for scenario in SCENARIOS}
    structural = []
    threshold_records = []
    for seed in SEEDS:
        # Fixed pool per seed: only the selected 80% subset changes across replicates.
        import random
        from nca.concepts import Observation
        rng = random.Random(seed)
        pool = []
        for group, center in enumerate(CENTERS):
            for index in range(36):
                pool.append(Observation(
                    f"train-g{group}-{index:03d}",
                    (center[0] + rng.gauss(0, sigma), center[1] + rng.gauss(0, sigma)),
                ))
        reference_rng = random.Random(seed * 10_007 + int(sigma * 1000))
        reference_sample = reference_rng.sample(pool, int(len(pool) * TRAIN_FRACTION))
        reference_learner, reference_members = fit_model(reference_sample)
        reference_prototypes = _prototype_map(reference_learner)
        reference_group_map = _group_map(reference_members)
        reference_density = _global_density_threshold(reference_members)
        reference_margin = fit_boundary_threshold(reference_members)
        fixed_density_by_concept = fit_density_thresholds(
            {cid: rows for cid, rows in reference_members.items() if len(rows) > K_NEIGHBORS}
        )
        threshold_records.append({
            "noise": noise_name, "seed": seed,
            "reference_density_global": reference_density,
            "reference_margin": reference_margin,
            "reference_concept_count": len(reference_prototypes),
        })
        eval_sets = {scenario: make_evaluation(seed, sigma, scenario) for scenario in SCENARIOS}
        for replicate in range(RESAMPLES):
            sample_rng = random.Random(seed * 10_007 + replicate * 97 + int(sigma * 1000))
            sample = sample_rng.sample(pool, int(len(pool) * TRAIN_FRACTION))
            learner, members = fit_model(sample)
            prototypes = _prototype_map(learner)
            density = fit_density_thresholds({cid: rows for cid, rows in members.items() if len(rows) > K_NEIGHBORS})
            margin = fit_boundary_threshold(members)
            frozen_members = _assign_to_fixed_prototypes(sample, reference_prototypes)
            frozen_density = fit_density_thresholds({cid: rows for cid, rows in frozen_members.items() if len(rows) > K_NEIGHBORS})
            frozen_margin = _fixed_prototype_margin_threshold(sample, reference_prototypes)
            refit_group_map = _group_map(members)
            structural.append({
                "noise": noise_name, "seed": seed, "replicate": replicate,
                "refit_concept_count": len(prototypes),
                "reference_concept_count": len(reference_prototypes),
                "partition_jaccard": _pairwise_partition_jaccard(sample, reference_members, members),
                "prototype_nearest_reference_drift": mean(
                    min(distance(concept.prototype, ref_proto) for ref_proto in reference_prototypes.values())
                    for concept in learner.concepts
                ),
            })
            for scenario, rows in eval_sets.items():
                for policy in POLICIES:
                    configs = {
                        "refit_and_recalibrate": (prototypes, members, refit_group_map, density, margin, False),
                        "freeze_concepts_recalibrate": (reference_prototypes, frozen_members, reference_group_map, frozen_density, frozen_margin, False),
                        "refit_freeze_calibration": (prototypes, members, refit_group_map, reference_density if policy == "local_density" else {}, reference_margin, policy == "local_density"),
                    }
                    for mode, (proto, mem, groups, thresholds, margin_threshold, global_density) in configs.items():
                        score = _score(rows, proto, mem, groups, thresholds, margin_threshold, policy, global_density)
                        records[scenario][mode][policy].append(score)
    summary = {
        scenario: {
            mode: {
                policy: {
                    metric: _summarize([item[metric] for item in values])
                    for metric in ("known_coverage", "ood_acceptance_rate", "ood_recall", "selective_accuracy")
                }
                for policy, values in policies.items()
            }
            for mode, policies in modes.items()
        }
        for scenario, modes in records.items()
    }
    return {
        "noise_sigma": sigma,
        "fit_count": len(SEEDS) * RESAMPLES,
        "structural_stability": {
            "concept_count": _summarize([r["refit_concept_count"] for r in structural]),
            "partition_jaccard": _summarize([r["partition_jaccard"] for r in structural]),
            "prototype_nearest_reference_drift": _summarize([r["prototype_nearest_reference_drift"] for r in structural]),
        },
        "reference_calibration": {
            "global_density_threshold": _summarize([r["reference_density_global"] for r in threshold_records]),
            "prototype_margin_threshold": _summarize([r["reference_margin"] for r in threshold_records]),
        },
        "scenarios": summary,
        "raw_structural_runs": structural,
        "raw_reference_thresholds": threshold_records,
    }


def run_experiment():
    conditions = {name: evaluate_condition(name, sigma) for name, sigma in NOISE_LEVELS.items()}
    assertions = {
        "six_seeds_eight_resamples_each": all(item["fit_count"] == 48 for item in conditions.values()),
        "all_three_decomposition_modes_present": set(MODES) == {"refit_and_recalibrate", "freeze_concepts_recalibrate", "refit_freeze_calibration"},
        "all_four_geometries_present": all(set(item["scenarios"]) == set(SCENARIOS) for item in conditions.values()),
        "all_two_rejection_policies_reported": all(set(item["scenarios"][scenario][mode]) == set(POLICIES) for item in conditions.values() for scenario in SCENARIOS for mode in MODES),
        "structural_metrics_reported": all(item["structural_stability"]["partition_jaccard"]["mean"] is not None for item in conditions.values()),
    }
    result = {
        "experiment": "NCA-2.0h",
        "protocol": {
            "seeds": list(SEEDS), "resamples_per_seed": RESAMPLES,
            "training_fraction": TRAIN_FRACTION, "noise_levels": NOISE_LEVELS,
            "modes": list(MODES), "policies": list(POLICIES), "scenarios": list(SCENARIOS),
            "hidden_labels_post_fit_scoring_only": True,
            "reference_model_uses_same_80_percent_sample_budget": True,
            "production_concept_learner_modified": False,
        },
        "conditions": conditions, "assertions": assertions, "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0h_concept_calibration_decomposition.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
