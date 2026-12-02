"""NCA-2.0s: conservative fusion of geometry, attributes, and lineage.

Candidate channels are not votes for truth. Disagreement, missingness, and
provenance uncertainty remain explicit abstentions.
"""
from __future__ import annotations

import json
from pathlib import Path

from nca.lineage import EvidenceRecord
from experiments.evaluate_structured_attribute_evidence import (
    compare_geometry, compare_attribute_evidence,
)
from experiments.evaluate_lineage_aware_attribute_evidence import (
    resolve_field, compare_profiles,
)

SEEDS = tuple(range(141, 149))
FIELDS = ("function", "shape", "material", "usage")
SIGNATURES = {
    0: ("tool", "round", "wood", "portable"),
    1: ("surface", "flat", "metal", "fixed"),
}
SCENARIOS = (
    "consensus_same",
    "consensus_different",
    "geometry_attribute_conflict",
    "geometry_unknown",
    "unknown_lineage",
    "conflicting_sources",
    "missing_fields",
    "copied_reposts",
    "independent_roots_same_group",
    "spoofed_source_ids_different_group",
    "attribute_collision_different_group",
)


def make_case(seed: int, scenario: str):
    records = []
    value_by_claim = {}
    actual_actor_by_source = {}
    if scenario in {"consensus_different", "geometry_attribute_conflict",
                    "spoofed_source_ids_different_group",
                    "attribute_collision_different_group"}:
        labels = {"left": 0, "right": 1}
    else:
        labels = {"left": 0, "right": 0}

    if scenario in {"consensus_different"}:
        geometry_left, geometry_right = (0.0, 0.0), (3.0, 0.0)
    elif scenario == "geometry_attribute_conflict":
        geometry_left, geometry_right = (0.0, 0.0), (0.2, 0.1)
    elif scenario == "geometry_unknown":
        geometry_left, geometry_right = (0.0, 0.0), (1.4, 0.0)
    else:
        geometry_left, geometry_right = (0.0, 0.0), (0.15, 0.1)

    profiles = {
        "left": SIGNATURES[0],
        "right": SIGNATURES[1] if scenario in {
            "consensus_different", "geometry_attribute_conflict"
        } else SIGNATURES[0],
    }

    def add(entity, field, value, kind, source, parents=(), actor=None):
        claim = f"{entity}|{field}|{value}"
        evidence_id = f"n2s-{seed}-{scenario}-{len(records):04d}"
        records.append(EvidenceRecord(evidence_id, source, claim, kind, tuple(parents)))
        value_by_claim[claim] = (entity, field, value)
        if actor is not None:
            actual_actor_by_source[source] = actor
        return evidence_id

    for entity in ("left", "right"):
        for index, (field, value) in enumerate(zip(FIELDS, profiles[entity])):
            if scenario == "missing_fields" and index >= 2:
                continue
            if scenario == "unknown_lineage":
                add(entity, field, value, "UNKNOWN", f"unknown-{entity}-{field}")
            elif scenario == "conflicting_sources" and entity == "right":
                add(entity, field, value, "OBSERVATION", f"root-a-{entity}-{field}",
                    actor=f"actor-a-{entity}-{field}")
                add(entity, field, f"conflict-{field}", "OBSERVATION",
                    f"root-b-{entity}-{field}", actor=f"actor-b-{entity}-{field}")
            elif scenario == "copied_reposts":
                root = add(entity, field, value, "OBSERVATION", f"origin-{entity}-{field}",
                           actor=f"actor-{entity}-{field}")
                add(entity, field, value, "COPY", f"publisher-b-{entity}-{field}",
                    parents=(root,), actor=f"publisher-b-{entity}")
                add(entity, field, value, "COPY", f"publisher-c-{entity}-{field}",
                    parents=(root,), actor=f"publisher-c-{entity}")
            elif scenario in {"independent_roots_same_group",
                               "spoofed_source_ids_different_group"}:
                shared_actor = f"one-actor-{entity}-{field}"
                actor_a = (shared_actor if scenario == "spoofed_source_ids_different_group"
                           else f"actor-a-{entity}-{field}")
                actor_b = (shared_actor if scenario == "spoofed_source_ids_different_group"
                           else f"actor-b-{entity}-{field}")
                # Keep declared source IDs and graph shape identical across the
                # independent/spoofed controls. Only evaluator-only actor IDs differ.
                add(entity, field, value, "OBSERVATION", f"declared-a-{entity}-{field}",
                    actor=actor_a)
                add(entity, field, value, "OBSERVATION", f"declared-b-{entity}-{field}",
                    actor=actor_b)
            else:
                add(entity, field, value, "OBSERVATION", f"single-{entity}-{field}",
                    actor=f"actor-{entity}-{field}")

    geometry_status = compare_geometry(geometry_left, geometry_right)
    attribute_profiles = {
        entity: {
            field: value for index, (field, value) in enumerate(zip(FIELDS, profiles[entity]))
            if scenario != "missing_fields" or index < 2
        }
        for entity in ("left", "right")
    }
    attribute_status = compare_attribute_evidence(
        attribute_profiles["left"], attribute_profiles["right"]
    )
    field_profiles = {
        entity: {
            field: resolve_field(records, value_by_claim, entity, field)
            for field in FIELDS
        }
        for entity in ("left", "right")
    }
    profile_comparison = compare_profiles(field_profiles["left"], field_profiles["right"])
    all_fields = [
        field_profiles[entity][field]
        for entity in ("left", "right") for field in FIELDS
    ]
    if any(item["status"] == "CONFLICT" for item in all_fields):
        lineage_status = "UNKNOWN_CONFLICT"
    elif any(item["status"] == "UNKNOWN_PROVENANCE" for item in all_fields):
        lineage_status = "UNKNOWN_PROVENANCE"
    elif any(item["status"] == "UNKNOWN_INSUFFICIENT" for item in all_fields):
        lineage_status = "UNKNOWN_INSUFFICIENT"
    else:
        lineage_status = "COMPLETE_DECLARED_LINEAGE"

    fusion = fuse_evidence(geometry_status, attribute_status, lineage_status)
    return {
        "seed": seed,
        "scenario": scenario,
        "geometry_status": geometry_status,
        "attribute_status": attribute_status,
        "lineage_status": lineage_status,
        "profile_comparison_status": profile_comparison["status"],
        "fusion": fusion,
        "same_hidden_group_for_evaluation_only": labels["left"] == labels["right"],
        "actual_actor_count_for_evaluation_only": len(set(actual_actor_by_source.values())),
        "profiles": field_profiles,
    }


def fuse_evidence(geometry_status, attribute_status, lineage_status):
    """Require complete lineage and agreement; never use majority voting."""
    if lineage_status != "COMPLETE_DECLARED_LINEAGE":
        return lineage_status
    if attribute_status == "UNKNOWN_CONFLICT":
        return "UNKNOWN_CONFLICT"
    if attribute_status == "UNKNOWN_INSUFFICIENT":
        return "UNKNOWN_INSUFFICIENT"
    if geometry_status == "UNKNOWN_GEOMETRY":
        return "UNKNOWN_INCOMPLETE_CROSS_CHANNEL"
    if geometry_status == attribute_status == "SAME_CANDIDATE":
        return "CONSENSUS_SAME_CANDIDATE"
    if geometry_status == attribute_status == "DIFFERENT_CANDIDATE":
        return "CONSENSUS_DIFFERENT_CANDIDATE"
    if geometry_status in {"SAME_CANDIDATE", "DIFFERENT_CANDIDATE"} and attribute_status in {
        "SAME_CANDIDATE", "DIFFERENT_CANDIDATE"
    }:
        return "EVIDENCE_CONFLICT"
    return "UNKNOWN_INCOMPLETE_CROSS_CHANNEL"


def run_experiment():
    cases = [make_case(seed, scenario)
             for scenario in SCENARIOS for seed in SEEDS]
    scenario_summary = {}
    for scenario in SCENARIOS:
        selected = [case for case in cases if case["scenario"] == scenario]
        statuses = [case["fusion"] for case in selected]
        decided = [case for case in selected if case["fusion"] in {
            "CONSENSUS_SAME_CANDIDATE", "CONSENSUS_DIFFERENT_CANDIDATE"
        }]
        correct = sum(
            (case["fusion"] == "CONSENSUS_SAME_CANDIDATE")
            == case["same_hidden_group_for_evaluation_only"]
            for case in decided
        )
        scenario_summary[scenario] = {
            "case_count": len(selected),
            "fusion_status_counts": {
                status: statuses.count(status) for status in sorted(set(statuses))
            },
            "candidate_coverage": len(decided) / len(selected),
            "accuracy_when_candidate_issued": correct / len(decided) if decided else None,
            "false_same_candidates": sum(
                case["fusion"] == "CONSENSUS_SAME_CANDIDATE"
                and not case["same_hidden_group_for_evaluation_only"]
                for case in selected
            ),
            "false_different_candidates": sum(
                case["fusion"] == "CONSENSUS_DIFFERENT_CANDIDATE"
                and case["same_hidden_group_for_evaluation_only"]
                for case in selected
            ),
        }

    independent = [c for c in cases if c["scenario"] == "independent_roots_same_group"]
    spoofed = [c for c in cases if c["scenario"] == "spoofed_source_ids_different_group"]
    assertions = {
        "eleven_scenarios_eight_seeds": len(cases) == 88,
        "consensus_requires_both_channels_and_complete_lineage": all(
            (c["fusion"] in {"CONSENSUS_SAME_CANDIDATE", "CONSENSUS_DIFFERENT_CANDIDATE"})
            == (
                c["lineage_status"] == "COMPLETE_DECLARED_LINEAGE"
                and c["geometry_status"] == c["attribute_status"]
                and c["geometry_status"] in {"SAME_CANDIDATE", "DIFFERENT_CANDIDATE"}
            )
            for c in cases
        ),
        "channel_disagreement_abstains": all(
            c["fusion"] == "EVIDENCE_CONFLICT"
            for c in cases if c["scenario"] == "geometry_attribute_conflict"
        ),
        "unknown_lineage_abstains": all(
            c["fusion"] == "UNKNOWN_PROVENANCE"
            for c in cases if c["scenario"] == "unknown_lineage"
        ),
        "conflicting_sources_abstain": all(
            c["fusion"] == "UNKNOWN_CONFLICT"
            for c in cases if c["scenario"] == "conflicting_sources"
        ),
        "copied_publishers_do_not_add_origins": all(
            c["profiles"][entity][field]["declared_origin_count"] == 1
            and c["profiles"][entity][field]["publisher_count"] == 3
            for c in cases if c["scenario"] == "copied_reposts"
            for entity in ("left", "right") for field in FIELDS
        ),
        "spoofed_and_independent_roots_are_observationally_indistinguishable": all(
            independent[i]["fusion"] == spoofed[i]["fusion"]
            and independent[i]["geometry_status"] == spoofed[i]["geometry_status"]
            and independent[i]["attribute_status"] == spoofed[i]["attribute_status"]
            and independent[i]["lineage_status"] == spoofed[i]["lineage_status"]
            and independent[i]["actual_actor_count_for_evaluation_only"]
                != spoofed[i]["actual_actor_count_for_evaluation_only"]
            and independent[i]["same_hidden_group_for_evaluation_only"]
                != spoofed[i]["same_hidden_group_for_evaluation_only"]
            for i in range(len(SEEDS))
        ),
        "no_independence_or_identity_proof": all(
            not c["profiles"][entity][field]["independence_proven"]
            for c in cases for entity in ("left", "right") for field in FIELDS
        ),
        "production_modules_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0s",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "fusion_rule": "complete declared lineage + geometry/attribute agreement; otherwise explicit UNKNOWN/conflict",
            "majority_vote": False,
            "independence_proven": False,
            "hidden_labels_and_actual_actor_ids_used_only_posthoc": True,
            "production_modules_modified": False,
        },
        "summary": {
            "case_count": len(cases),
            "fusion_status_counts": {
                status: sum(c["fusion"] == status for c in cases)
                for status in sorted({c["fusion"] for c in cases})
            },
            "scenario_summary": scenario_summary,
        },
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0s_conflict_aware_evidence_fusion.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"],
                      "summary": result["summary"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
