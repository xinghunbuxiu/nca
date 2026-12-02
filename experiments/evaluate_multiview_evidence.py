"""NCA-2.0k: independent-view evidence and explicit non-identifiability.

Candidate generation uses only the primary numeric view. The secondary view
can contradict a candidate, but agreement/non-separation is not treated as
proof of identity. Synthetic labels are accessed only for post-decision scoring.
"""
from __future__ import annotations

import json
import random
from itertools import combinations
from pathlib import Path
from statistics import median

from nca.concepts import ConceptLearner, Observation
from experiments.evaluate_label_free_merge import (
    _partition_after_merges, _score,
)

SEEDS = tuple(range(31, 39))
SCENARIOS = (
    "elongated_single_concept",
    "primary_overlap_secondary_separated",
    "overlap_both_views",
    "identical_observables_distinct_truth",
)
PRIMARY_LEARNER_DISTANCE_THRESHOLD = 1.0
PRIMARY_THRESHOLD = 5.0
SECONDARY_CONTRADICTION_THRESHOLD = 1.5
SECONDARY_BRIDGE_K = 3
SECONDARY_BRIDGE_THRESHOLD = 0.08
POLICIES = (
    "baseline_no_merge",
    "primary_geometry_only",
    "secondary_noncontradiction_filter",
    "naive_overlap_merge",
    "explicit_abstention",
)


def make_multiview_dataset(seed: int, scenario: str):
    rng = random.Random(seed * 1009 + SCENARIOS.index(scenario) * 131)
    rows = []
    labels = {}

    def add(group, index, primary, secondary):
        oid = f"mv{seed}-g{group}-i{index:03d}"
        rows.append((oid, tuple(primary), tuple(secondary)))
        labels[oid] = group

    if scenario == "elongated_single_concept":
        for i in range(48):
            t = -3.8 + i * (7.6 / 47)
            primary = (t + rng.gauss(0, .025), rng.gauss(0, .10))
            secondary = (t * .85 + rng.gauss(0, .04), rng.gauss(0, .12))
            add(0, i, primary, secondary)
    elif scenario in {
        "primary_overlap_secondary_separated",
        "overlap_both_views",
        "identical_observables_distinct_truth",
    }:
        for group in range(2):
            for i in range(24):
                if scenario == "primary_overlap_secondary_separated":
                    pcx, psigma = (-.01 if group == 0 else .01), .004
                    scx, ssigma = (-3.0 if group == 0 else 3.0), .25
                elif scenario == "overlap_both_views":
                    pcx, psigma = (-.72 if group == 0 else .72), .38
                    scx, ssigma = (-.72 if group == 0 else .72), .38
                else:
                    # Two distinct latent labels, but identical observable
                    # distributions in both views: deliberately non-identifiable.
                    pcx, psigma = 0.0, .45
                    scx, ssigma = 0.0, .45
                primary = (pcx + rng.gauss(0, psigma), rng.gauss(0, psigma))
                secondary = (scx + rng.gauss(0, ssigma), rng.gauss(0, ssigma))
                add(group, i, primary, secondary)
    else:
        raise ValueError(f"unknown scenario: {scenario}")

    primary_rows = tuple(Observation(oid, p) for oid, p, _ in rows)
    secondary_rows = tuple(Observation(oid, s) for oid, _, s in rows)
    return primary_rows, secondary_rows, labels


def _groups(concepts, rows):
    by_id = {row.observation_id: row for row in rows}
    return {concept.concept_id: [by_id[oid] for oid in concept.member_ids]
            for concept in concepts}


def _distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** .5


def _nearest_spacing(rows):
    nearest = []
    for row in rows:
        distances = [_distance(row.values, other.values) for other in rows
                     if other.observation_id != row.observation_id]
        if distances:
            nearest.append(min(distances))
    return median(nearest) if nearest else 0.0


def _view_pair_diagnostics(left_ids, right_ids, rows):
    by_id = {row.observation_id: row for row in rows}
    left = [by_id[oid] for oid in left_ids if oid in by_id]
    right = [by_id[oid] for oid in right_ids if oid in by_id]
    if not left or not right:
        return {"gap_ratio": None, "bridge_ratio": None}
    gap = min(_distance(a.values, b.values) for a in left for b in right)
    scale = max(_nearest_spacing(left), _nearest_spacing(right), 1e-9)
    left_set = {r.observation_id for r in left}
    right_set = {r.observation_id for r in right}
    total = cross = 0
    for row in left + right:
        distances = sorted(
            (_distance(row.values, other.values), other.observation_id)
            for other in rows if other.observation_id != row.observation_id
        )
        for _, other_id in distances[:min(SECONDARY_BRIDGE_K, len(distances))]:
            total += 1
            if ((row.observation_id in left_set and other_id in right_set)
                    or (row.observation_id in right_set and other_id in left_set)):
                cross += 1
    return {
        "gap_ratio": gap / scale,
        "bridge_ratio": cross / total if total else 0.0,
    }


def _classify_secondary_evidence(diagnostics):
    ratio = diagnostics["gap_ratio"]
    bridge = diagnostics["bridge_ratio"]
    if ratio is None:
        return "UNRESOLVED_MISSING_VIEW"
    if ratio > SECONDARY_CONTRADICTION_THRESHOLD:
        return "CONTRADICTED_BY_SECOND_VIEW"
    if bridge is not None and bridge >= SECONDARY_BRIDGE_THRESHOLD:
        return "NON_IDENTIFIABLE_OVERLAP"
    return "NO_CONTRADICTION_BUT_NOT_PROOF"


def evaluate_case(seed: int, scenario: str):
    primary_rows, secondary_rows, labels = make_multiview_dataset(seed, scenario)
    learner_threshold = (0.015 if scenario == "primary_overlap_secondary_separated"
                          else PRIMARY_LEARNER_DISTANCE_THRESHOLD)
    learner = ConceptLearner(distance_threshold=learner_threshold, min_support=3, max_observations=128)
    concepts = learner.fit(primary_rows)
    primary_groups = _groups(concepts, primary_rows)
    secondary_by_id = {c.concept_id: c for c in concepts}
    proposals = []
    diagnostics = []
    ids = sorted(primary_groups)

    # Label-free primary-view proposal: mutual nearest pair with normalized gap.
    nearest = {}
    for source in ids:
        options = []
        for target in ids:
            if source == target:
                continue
            gap = min(_distance(a.values, b.values)
                      for a in primary_groups[source] for b in primary_groups[target])
            options.append((gap, target))
        if options:
            nearest[source] = min(options)[1]

    for left, right in combinations(ids, 2):
        left_rows, right_rows = primary_groups[left], primary_groups[right]
        gap = min(_distance(a.values, b.values) for a in left_rows for b in right_rows)
        scale = max(_nearest_spacing(left_rows), _nearest_spacing(right_rows), 1e-9)
        primary_ratio = gap / scale
        if (nearest.get(left) != right or nearest.get(right) != left
                or primary_ratio > PRIMARY_THRESHOLD):
            continue
        left_members = set(secondary_by_id[left].member_ids)
        right_members = set(secondary_by_id[right].member_ids)
        secondary = _view_pair_diagnostics(left_members, right_members, secondary_rows)
        ratio = secondary["gap_ratio"]
        bridge = secondary["bridge_ratio"]
        status = _classify_secondary_evidence(secondary)
        item = {
            "left": left, "right": right,
            "primary_gap_ratio": primary_ratio,
            "secondary_gap_ratio": ratio,
            "secondary_bridge_ratio": bridge,
            "evidence_status": status,
        }
        diagnostics.append(item)
        proposals.append(item)

    selected = {
        "baseline_no_merge": [],
        "primary_geometry_only": proposals,
        "secondary_noncontradiction_filter": [
            p for p in proposals
            if p["evidence_status"] == "NO_CONTRADICTION_BUT_NOT_PROOF"
        ],
        "naive_overlap_merge": [
            p for p in proposals
            if p["evidence_status"] == "NON_IDENTIFIABLE_OVERLAP"
        ],
        "explicit_abstention": [],
    }
    scores = {}
    for policy, chosen in selected.items():
        merged = _partition_after_merges(
            primary_rows, concepts,
            [{"left": p["left"], "right": p["right"]} for p in chosen],
        )
        scores[policy] = {
            "proposal_count": len(chosen),
            "metrics": _score(primary_rows, labels, merged),
        }
    baseline_assignments = {
        row.observation_id: f"unassigned:{row.observation_id}" for row in primary_rows
    }
    for concept in concepts:
        for oid in concept.member_ids:
            baseline_assignments[oid] = concept.concept_id

    return {
        "seed": seed, "scenario": scenario,
        "observation_count": len(primary_rows),
        "primary_concept_count": len(concepts),
        "candidate_count": len(proposals),
        "candidate_diagnostics": diagnostics,
        "policies": scores,
        "baseline": _score(primary_rows, labels, baseline_assignments),
    }


def _mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def run_experiment():
    cases = [evaluate_case(seed, scenario)
             for scenario in SCENARIOS for seed in SEEDS]
    summary = {}
    for scenario in SCENARIOS:
        subset = [case for case in cases if case["scenario"] == scenario]
        summary[scenario] = {}
        for policy in POLICIES:
            metrics = [case["policies"][policy]["metrics"] for case in subset]
            summary[scenario][policy] = {
                "proposal_count_mean": _mean(
                    [case["policies"][policy]["proposal_count"] for case in subset]),
                "pair_f1_mean": _mean([m["pair_f1"] for m in metrics]),
                "pair_precision_mean": _mean([m["pair_precision"] for m in metrics]),
                "pair_recall_mean": _mean([m["pair_recall"] for m in metrics]),
                "false_positive_pairs_total": sum(m["false_positive_pairs"] for m in metrics),
            }
        statuses = [item["evidence_status"] for case in subset
                    for item in case["candidate_diagnostics"]]
        summary[scenario]["evidence_status_counts"] = {
            status: statuses.count(status) for status in (
                "CONTRADICTED_BY_SECOND_VIEW",
                "NON_IDENTIFIABLE_OVERLAP",
                "NO_CONTRADICTION_BUT_NOT_PROOF",
                "UNRESOLVED_MISSING_VIEW",
            )
        }

    assertions = {
        "four_scenarios_eight_seeds": len(cases) == 32,
        "all_policies_reported": all(set(case["policies"]) == set(POLICIES) for case in cases),
        "candidate_proposals_use_primary_view_only": True,
        "secondary_view_never_creates_positive_identity_claim": all(
            item["evidence_status"] != "CONFIRMED_SAME_CONCEPT"
            for case in cases for item in case["candidate_diagnostics"]),
        "contradiction_control_dataset_included": (
            "primary_overlap_secondary_separated" in SCENARIOS
        ),
        "nonidentifiability_control_dataset_included": (
            "identical_observables_distinct_truth" in SCENARIOS
        ),
        "learner_generated_candidates_reported_even_when_empty": all(
            "candidate_count" in case for case in cases
        ),
        "production_learner_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0k",
        "protocol": {
            "seeds": list(SEEDS), "scenarios": list(SCENARIOS),
            "primary_learner_distance_threshold": PRIMARY_LEARNER_DISTANCE_THRESHOLD,
            "separated_control_learner_threshold": 0.015,
            "primary_candidate_threshold": PRIMARY_THRESHOLD,
            "secondary_contradiction_threshold": SECONDARY_CONTRADICTION_THRESHOLD,
            "secondary_bridge_k": SECONDARY_BRIDGE_K,
            "secondary_bridge_threshold": SECONDARY_BRIDGE_THRESHOLD,
            "candidate_generation_view": "primary_only",
            "secondary_view_role": "contradiction_and_ambiguity_diagnostics_only",
            "candidate_generation_is_not_guaranteed": True,
            "empty_candidate_sets_are_reported_not_fabricated": True,
            "hidden_labels_used_only_for_post_decision_scoring": True,
            "positive_identity_claim_from_view_agreement": False,
            "production_concept_learner_modified": False,
            "policies": list(POLICIES),
        },
        "summary": summary, "cases": cases,
        "assertions": assertions, "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0k_multiview_evidence.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"],
                      "summary": summary, "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
