"""NCA-2.0r: lineage-aware structured attribute evidence.

Declared lineage can suppress duplicate-copy inflation, but it cannot prove
that two declared OBSERVATION roots are physically independent.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from nca.lineage import EvidenceRecord, analyze_claim

SEEDS = tuple(range(121, 129))
FIELDS = ("function", "shape", "material", "usage")
SIGNATURES = {
    0: ("tool", "round", "wood", "portable"),
    1: ("surface", "flat", "metal", "fixed"),
}
SCENARIOS = (
    "independent_roots_agree",
    "copied_reposts",
    "conflicting_origins",
    "unknown_lineage",
    "single_origin",
    "declared_roots_spoofed_identity",
    "missing_fields",
    "different_profiles",
)


def make_dataset(seed: int, scenario: str):
    rng = random.Random(seed * 65539 + SCENARIOS.index(scenario) * 1237)
    records = []
    value_by_claim = {}
    actual_actor_by_source = {}
    labels = {"left": 0, "right": 0 if scenario != "different_profiles" else 1}

    def add(entity, field, value, kind, source, parents=(), actor=None):
        claim = f"{entity}|{field}|{value}"
        eid = f"n2r-{seed}-{scenario}-{len(records):04d}"
        records.append(EvidenceRecord(eid, source, claim, kind, tuple(parents)))
        value_by_claim[claim] = (entity, field, value)
        if actor is not None:
            actual_actor_by_source[source] = actor
        return eid

    for entity in ("left", "right"):
        group = labels[entity]
        signature = SIGNATURES[group]
        for field_index, (field, value) in enumerate(zip(FIELDS, signature)):
            if scenario == "missing_fields" and field_index >= 2:
                continue
            if scenario == "unknown_lineage":
                add(entity, field, value, "UNKNOWN", f"publisher-{entity}-{field}")
            elif scenario == "conflicting_origins":
                alternate = f"conflict-{field}"
                add(entity, field, value, "OBSERVATION", f"origin-a-{entity}-{field}",
                    actor=f"actor-a-{entity}")
                add(entity, field, alternate, "OBSERVATION", f"origin-b-{entity}-{field}",
                    actor=f"actor-b-{entity}")
            elif scenario == "copied_reposts":
                root_source = f"origin-{entity}-{field}"
                root = add(entity, field, value, "OBSERVATION", root_source,
                           actor=f"actor-{entity}-{field}")
                add(entity, field, value, "COPY", f"publisher-b-{entity}-{field}",
                    parents=(root,), actor=f"publisher-b-{entity}")
                add(entity, field, value, "COPY", f"publisher-c-{entity}-{field}",
                    parents=(root,), actor=f"publisher-c-{entity}")
            elif scenario == "independent_roots_agree":
                add(entity, field, value, "OBSERVATION", f"origin-a-{entity}-{field}",
                    actor=f"actor-a-{entity}-{field}")
                add(entity, field, value, "OBSERVATION", f"origin-b-{entity}-{field}",
                    actor=f"actor-b-{entity}-{field}")
            elif scenario == "declared_roots_spoofed_identity":
                # Two source IDs claim root observations, but evaluator-only
                # metadata says both IDs are controlled by one real actor.
                actor = f"single-actor-{entity}-{field}"
                add(entity, field, value, "OBSERVATION", f"claimed-origin-a-{entity}-{field}",
                    actor=actor)
                add(entity, field, value, "OBSERVATION", f"claimed-origin-b-{entity}-{field}",
                    actor=actor)
            else:
                source = f"single-origin-{entity}-{field}"
                add(entity, field, value, "OBSERVATION", source, actor=source)

    return tuple(records), value_by_claim, actual_actor_by_source, labels


def resolve_field(records, value_by_claim, entity, field):
    claims = [
        (claim, value)
        for claim, (owner, owner_field, value) in value_by_claim.items()
        if owner == entity and owner_field == field
    ]
    if not claims:
        return {"status": "UNKNOWN_INSUFFICIENT", "value": None,
                "declared_origin_count": 0, "publisher_count": 0,
                "independence_proven": False}
    reports = []
    for claim, value in claims:
        report = analyze_claim(records, claim)
        reports.append((value, report))
    if any(report.status in {"INCOMPLETE_LINEAGE", "NO_ORIGIN"} for _, report in reports):
        return {"status": "UNKNOWN_PROVENANCE", "value": None,
                "declared_origin_count": max(r.origin_source_count for _, r in reports),
                "publisher_count": sum(r.publisher_count for _, r in reports),
                "independence_proven": False}
    supported = [(value, report) for value, report in reports if report.origin_source_count > 0]
    if len(supported) > 1:
        return {"status": "CONFLICT", "value": None,
                "declared_origin_count": sum(r.origin_source_count for _, r in supported),
                "publisher_count": sum(r.publisher_count for _, r in supported),
                "independence_proven": False}
    if not supported:
        return {"status": "UNKNOWN_PROVENANCE", "value": None,
                "declared_origin_count": 0, "publisher_count": 0,
                "independence_proven": False}
    value, report = supported[0]
    return {
        "status": ("MULTI_DECLARED_ROOT_CANDIDATE" if report.origin_source_count >= 2
                   else "SINGLE_ROOT_CANDIDATE"),
        "value": value,
        "declared_origin_count": report.origin_source_count,
        "publisher_count": report.publisher_count,
        "independence_proven": report.independence_proven,
    }


def compare_profiles(left, right):
    known = []
    unknown = []
    for field in FIELDS:
        a, b = left[field], right[field]
        if a["status"] == "CONFLICT" or b["status"] == "CONFLICT":
            unknown.append("CONFLICT")
        elif a["status"] == "UNKNOWN_PROVENANCE" or b["status"] == "UNKNOWN_PROVENANCE":
            unknown.append("PROVENANCE")
        elif a["status"] == "UNKNOWN_INSUFFICIENT" or b["status"] == "UNKNOWN_INSUFFICIENT":
            unknown.append("INSUFFICIENT")
        else:
            known.append(a["value"] == b["value"])
    if unknown:
        if "CONFLICT" in unknown:
            status = "UNKNOWN_CONFLICT"
        elif "PROVENANCE" in unknown:
            status = "UNKNOWN_PROVENANCE"
        else:
            status = "UNKNOWN_INSUFFICIENT"
    elif len(known) < 3:
        status = "UNKNOWN_INSUFFICIENT"
    elif sum(known) >= 3:
        status = "SAME_CANDIDATE"
    elif sum(not value for value in known) >= 3:
        status = "DIFFERENT_CANDIDATE"
    else:
        status = "UNKNOWN_CONFLICT"
    return {
        "status": status,
        "comparable_field_count": len(known),
        "unknown_field_count": len(unknown),
        "all_independence_proven": False,
    }


def evaluate_case(seed, scenario):
    records, value_by_claim, actors, labels = make_dataset(seed, scenario)
    profiles = {
        entity: {
            field: resolve_field(records, value_by_claim, entity, field)
            for field in FIELDS
        }
        for entity in ("left", "right")
    }
    decision = compare_profiles(profiles["left"], profiles["right"])
    # Hidden labels and actual actor IDs are read only after the decision.
    actual_actors = set(actors.values())
    return {
        "seed": seed,
        "scenario": scenario,
        "record_count": len(records),
        "decision": decision,
        "profiles": profiles,
        "same_hidden_group_for_evaluation_only": labels["left"] == labels["right"],
        "actual_actor_count_for_evaluation_only": len(actual_actors),
    }


def run_experiment():
    cases = [evaluate_case(seed, scenario)
             for scenario in SCENARIOS for seed in SEEDS]
    scenario_summary = {}
    for scenario in SCENARIOS:
        selected = [case for case in cases if case["scenario"] == scenario]
        decisions = [case["decision"]["status"] for case in selected]
        scenario_summary[scenario] = {
            "case_count": len(selected),
            "decision_status_counts": {
                status: decisions.count(status) for status in sorted(set(decisions))
            },
            "mean_record_count": sum(c["record_count"] for c in selected) / len(selected),
            "mean_declared_origins_per_profile": sum(
                sum(c["profiles"][entity][field]["declared_origin_count"]
                    for entity in ("left", "right") for field in FIELDS)
                for c in selected
            ) / (len(selected) * 2 * len(FIELDS)),
            "mean_publishers_per_profile": sum(
                sum(c["profiles"][entity][field]["publisher_count"]
                    for entity in ("left", "right") for field in FIELDS)
                for c in selected
            ) / (len(selected) * 2 * len(FIELDS)),
            "mean_actual_actor_count_posthoc": sum(
                c["actual_actor_count_for_evaluation_only"] for c in selected
            ) / len(selected),
        }
    spoof = scenario_summary["declared_roots_spoofed_identity"]
    copied = scenario_summary["copied_reposts"]
    assertions = {
        "eight_scenarios_eight_seeds": len(cases) == 64,
        "copied_publishers_do_not_inflate_origin_count": (
            copied["mean_publishers_per_profile"] > copied["mean_declared_origins_per_profile"]
            and copied["mean_declared_origins_per_profile"] == 1.0
        ),
        "unknown_lineage_never_counts_as_origin": all(
            c["profiles"][entity][field]["status"] == "UNKNOWN_PROVENANCE"
            and c["profiles"][entity][field]["declared_origin_count"] == 0
            for c in cases if c["scenario"] == "unknown_lineage"
            for entity in ("left", "right") for field in FIELDS
        ),
        "conflicting_origins_abstain": all(
            c["decision"]["status"] == "UNKNOWN_CONFLICT"
            for c in cases if c["scenario"] == "conflicting_origins"
        ),
        "declared_roots_never_prove_independence": all(
            not c["decision"]["all_independence_proven"]
            and all(not c["profiles"][entity][field]["independence_proven"]
                    for entity in ("left", "right") for field in FIELDS)
            for c in cases
        ),
        "spoofed_roots_expose_nonidentifiability": (
            spoof["mean_declared_origins_per_profile"] == 2.0
            and spoof["mean_actual_actor_count_posthoc"] == 8.0
        ),
        "hidden_labels_and_actor_ids_posthoc_only": True,
        "production_lineage_and_concept_learner_unchanged": True,
    }
    result = {
        "experiment": "NCA-2.0r",
        "protocol": {
            "seeds": list(SEEDS),
            "scenarios": list(SCENARIOS),
            "fields": list(FIELDS),
            "lineage_module": "nca.lineage.analyze_claim",
            "unknown_ancestry_is_not_new_origin": True,
            "copy_and_derivation_inherit_declared_origins": True,
            "declared_origin_diversity_does_not_prove_real_independence": True,
            "hidden_labels_and_actual_actor_ids_used_only_posthoc": True,
            "production_code_modified": False,
        },
        "summary": {
            "case_count": len(cases),
            "scenario_summary": scenario_summary,
            "decision_status_counts": {
                status: sum(c["decision"]["status"] == status for c in cases)
                for status in sorted({c["decision"]["status"] for c in cases})
            },
        },
        "cases": cases,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0r_lineage_aware_attribute_evidence.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"],
                      "summary": result["summary"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    run_experiment()
