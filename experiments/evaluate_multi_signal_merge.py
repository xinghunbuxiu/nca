"""NCA-2.0j: multi-signal diagnostics and explicit merge abstention.

All proposal signals use unlabeled geometry. Synthetic labels are accessed only
after decisions are fixed, for pairwise scoring.
"""
from __future__ import annotations

import json
import random
from itertools import combinations
from pathlib import Path
from statistics import median

from nca.concepts import ConceptLearner
from experiments.evaluate_label_free_merge import (
    make_dataset, _distance, _score, _partition_after_merges,
)

SEEDS = tuple(range(21, 29))
SCENARIOS = (
    "elongated_single_concept", "nearby_distinct_concepts",
    "overlapping_distinct_concepts", "well_separated_distinct_concepts",
)
PRIMARY_GEOMETRY_THRESHOLD = 1.5
BRIDGE_K = 3
BRIDGE_THRESHOLD = 0.08
RESAMPLE_COUNT = 8
RESAMPLE_FRACTION = 0.8
STABILITY_THRESHOLD = 0.75
FEATURE_SCALES = ((0.5, 2.0), (2.0, 0.5))
FEATURE_ROBUSTNESS_THRESHOLD = 1.0
POLICIES = ("geometry_only", "geometry_plus_bridge", "geometry_plus_stability",
            "geometry_plus_feature_robustness", "two_of_three_consensus",
            "all_signals_conservative")


def _concept_members(concepts, rows):
    by_id = {r.observation_id: r for r in rows}
    return {c.concept_id: [by_id[oid] for oid in c.member_ids] for c in concepts}


def _nearest_scale(rows):
    values = []
    for row in rows:
        ds = [_distance(row.values, other.values) for other in rows
              if row.observation_id != other.observation_id]
        if ds:
            values.append(min(ds))
    return median(values) if values else 0.0


def _pair_geometry(left_rows, right_rows, scale_x=1.0, scale_y=1.0):
    def transform(row):
        return (row.values[0] * scale_x, row.values[1] * scale_y)
    gap = min(_distance(transform(a), transform(b))
              for a in left_rows for b in right_rows)
    within = max(_nearest_scale_transformed(left_rows, transform),
                 _nearest_scale_transformed(right_rows, transform), 1e-9)
    return gap / within


def _nearest_scale_transformed(rows, transform):
    values = []
    for row in rows:
        ds = [_distance(transform(row), transform(other)) for other in rows
              if row.observation_id != other.observation_id]
        if ds:
            values.append(min(ds))
    return median(values) if values else 0.0


def _knn_bridge_ratio(left_rows, right_rows, all_rows, k=BRIDGE_K):
    left = {r.observation_id for r in left_rows}
    right = {r.observation_id for r in right_rows}
    total = cross = 0
    for row in all_rows:
        if row.observation_id not in left | right:
            continue
        ds = sorted((_distance(row.values, other.values), other.observation_id)
                    for other in all_rows if other.observation_id != row.observation_id)
        neighbors = ds[:min(k, len(ds))]
        total += len(neighbors)
        cross += sum((row.observation_id in left and oid in right) or
                     (row.observation_id in right and oid in left)
                     for _, oid in neighbors)
    return cross / total if total else 0.0


def _mutual_nearest_pair(concepts, rows, left_id, right_id, threshold):
    groups = _concept_members(concepts, rows)
    ids = sorted(groups)
    nearest = {}
    for source in ids:
        candidates = []
        for target in ids:
            if target == source:
                continue
            gap = min(_distance(a.values, b.values)
                      for a in groups[source] for b in groups[target])
            candidates.append((gap, target))
        if candidates:
            nearest[source] = min(candidates)[1]
    if nearest.get(left_id) != right_id or nearest.get(right_id) != left_id:
        return False
    return _pair_geometry(groups[left_id], groups[right_id]) <= threshold


def _resampling_stability(rows, concepts, left_id, right_id, threshold, seed):
    """Map original concepts to resampled concepts by member Jaccard overlap."""
    original = _concept_members(concepts, rows)
    original_ids = set(original[left_id]) | set(original[right_id])
    successes = 0
    for replicate in range(RESAMPLE_COUNT):
        rng = random.Random(seed * 100003 + replicate * 101)
        sample = rng.sample(list(rows), max(3, int(len(rows) * RESAMPLE_FRACTION)))
        learner = ConceptLearner(distance_threshold=2.5, min_support=3, max_observations=128)
        fitted = learner.fit(tuple(sample))
        fitted_groups = _concept_members(fitted, sample)
        mapping = {}
        used = set()
        for old_id in (left_id, right_id):
            old_members = {r.observation_id for r in original[old_id]} & {r.observation_id for r in sample}
            candidates = []
            for new_id, members in fitted_groups.items():
                new_members = {r.observation_id for r in members}
                union = old_members | new_members
                jaccard = len(old_members & new_members) / len(union) if union else 0.0
                candidates.append((jaccard, new_id))
            candidates.sort(reverse=True)
            if not candidates or candidates[0][0] < 0.35 or candidates[0][1] in used:
                mapping[old_id] = None
            else:
                mapping[old_id] = candidates[0][1]
                used.add(candidates[0][1])
        a, b = mapping[left_id], mapping[right_id]
        if a is not None and b is not None and _mutual_nearest_pair(fitted, sample, a, b, threshold):
            successes += 1
    return successes / RESAMPLE_COUNT


def evaluate_case(seed, scenario):
    rows, labels = make_dataset(seed, scenario)
    learner = ConceptLearner(distance_threshold=2.5, min_support=3, max_observations=128)
    concepts = learner.fit(rows)
    groups = _concept_members(concepts, rows)
    ids = sorted(groups)
    geometry_candidates = []
    diagnostics = []
    for left_id, right_id in combinations(ids, 2):
        gap_ratio = _pair_geometry(groups[left_id], groups[right_id])
        mutual = _mutual_nearest_pair(concepts, rows, left_id, right_id, PRIMARY_GEOMETRY_THRESHOLD)
        if not mutual:
            continue
        bridge = _knn_bridge_ratio(groups[left_id], groups[right_id], rows)
        stability = _resampling_stability(rows, concepts, left_id, right_id,
                                          PRIMARY_GEOMETRY_THRESHOLD, seed + len(diagnostics))
        feature_ratios = [_pair_geometry(groups[left_id], groups[right_id], sx, sy)
                          for sx, sy in FEATURE_SCALES]
        feature_robustness = sum(r <= PRIMARY_GEOMETRY_THRESHOLD for r in feature_ratios) / len(feature_ratios)
        signals = {
            "bridge": bridge >= BRIDGE_THRESHOLD,
            "stability": stability >= STABILITY_THRESHOLD,
            "feature_robustness": feature_robustness >= FEATURE_ROBUSTNESS_THRESHOLD,
        }
        item = {"left": left_id, "right": right_id, "gap_ratio": gap_ratio,
                "bridge_ratio": bridge, "resampling_stability": stability,
                "feature_robustness": feature_robustness, "signals": signals}
        diagnostics.append(item)
        geometry_candidates.append(item)

    selected = {
        "geometry_only": geometry_candidates,
        "geometry_plus_bridge": [x for x in geometry_candidates if x["signals"]["bridge"]],
        "geometry_plus_stability": [x for x in geometry_candidates if x["signals"]["stability"]],
        "geometry_plus_feature_robustness": [x for x in geometry_candidates if x["signals"]["feature_robustness"]],
        "two_of_three_consensus": [x for x in geometry_candidates if sum(x["signals"].values()) >= 2],
        "all_signals_conservative": [x for x in geometry_candidates if all(x["signals"].values())],
    }
    baseline = {r.observation_id: f"unassigned:{r.observation_id}" for r in rows}
    for c in concepts:
        for oid in c.member_ids:
            baseline[oid] = c.concept_id
    scores = {}
    for policy, proposals in selected.items():
        merged = _partition_after_merges(rows, concepts, proposals)
        scores[policy] = {"proposal_count": len(proposals), "metrics": _score(rows, labels, merged)}
    return {"seed": seed, "scenario": scenario, "observation_count": len(rows),
            "concept_count": len(concepts), "candidate_count": len(geometry_candidates),
            "candidate_diagnostics": diagnostics, "policies": scores,
            "baseline": _score(rows, labels, baseline)}


def _mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def run_experiment():
    cases = [evaluate_case(seed, scenario) for scenario in SCENARIOS for seed in SEEDS]
    summary = {}
    for scenario in SCENARIOS:
        subset = [x for x in cases if x["scenario"] == scenario]
        summary[scenario] = {}
        for policy in POLICIES:
            summary[scenario][policy] = {
                "proposal_count_mean": _mean([x["policies"][policy]["proposal_count"] for x in subset]),
                "pair_precision_mean": _mean([x["policies"][policy]["metrics"]["pair_precision"] for x in subset]),
                "pair_recall_mean": _mean([x["policies"][policy]["metrics"]["pair_recall"] for x in subset]),
                "pair_f1_mean": _mean([x["policies"][policy]["metrics"]["pair_f1"] for x in subset]),
                "false_positive_pairs_total": sum(x["policies"][policy]["metrics"]["false_positive_pairs"] for x in subset),
            }
    assertions = {
        "all_four_scenarios_and_eight_seeds": len(cases) == 32,
        "all_six_policies_reported": all(set(x["policies"]) == set(POLICIES) for x in cases),
        "every_candidate_has_three_auxiliary_signals": all(
            set(c["signals"]) == {"bridge", "stability", "feature_robustness"}
            for x in cases for c in x["candidate_diagnostics"]),
        "overlap_failure_is_visible": summary["overlapping_distinct_concepts"]["geometry_only"]["false_positive_pairs_total"] > 0,
        "conservative_abstention_is_measured": all(
            summary[s]["all_signals_conservative"]["proposal_count_mean"] <=
            summary[s]["geometry_only"]["proposal_count_mean"] for s in SCENARIOS),
    }
    result = {
        "experiment": "NCA-2.0j",
        "protocol": {
            "seeds": list(SEEDS), "scenarios": list(SCENARIOS),
            "geometry_threshold": PRIMARY_GEOMETRY_THRESHOLD, "bridge_k": BRIDGE_K,
            "bridge_threshold": BRIDGE_THRESHOLD, "resamples_per_candidate": RESAMPLE_COUNT,
            "resample_fraction": RESAMPLE_FRACTION, "stability_threshold": STABILITY_THRESHOLD,
            "feature_scales": [list(x) for x in FEATURE_SCALES],
            "feature_robustness_threshold": FEATURE_ROBUSTNESS_THRESHOLD,
            "policies": list(POLICIES), "proposal_labels_used": False,
            "hidden_labels_used_only_for_post_decision_scoring": True,
            "production_concept_learner_modified": False,
        },
        "summary": summary, "cases": cases, "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0j_multi_signal_merge_abstention.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"],
                      "summary": summary, "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
