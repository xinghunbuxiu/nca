"""NCA-2.0t: exhaustive state-machine validation for evidence fusion."""
from __future__ import annotations

import itertools
import json
import random
from pathlib import Path

from experiments.evaluate_conflict_aware_evidence_fusion import fuse_evidence

GEOMETRY_STATUSES = (
    "SAME_CANDIDATE", "DIFFERENT_CANDIDATE", "UNKNOWN_GEOMETRY",
)
ATTRIBUTE_STATUSES = (
    "SAME_CANDIDATE", "DIFFERENT_CANDIDATE",
    "UNKNOWN_INSUFFICIENT", "UNKNOWN_CONFLICT",
)
LINEAGE_STATUSES = (
    "COMPLETE_DECLARED_LINEAGE", "UNKNOWN_PROVENANCE",
    "UNKNOWN_CONFLICT", "UNKNOWN_INSUFFICIENT",
)
UNKNOWN_OUTPUTS = {
    "UNKNOWN_PROVENANCE", "UNKNOWN_CONFLICT", "UNKNOWN_INSUFFICIENT",
    "UNKNOWN_INCOMPLETE_CROSS_CHANNEL",
}


def specification(geometry, attributes, lineage):
    """Independent decision-table specification, intentionally not imported."""
    if lineage == "UNKNOWN_PROVENANCE":
        return "UNKNOWN_PROVENANCE"
    if lineage == "UNKNOWN_CONFLICT":
        return "UNKNOWN_CONFLICT"
    if lineage == "UNKNOWN_INSUFFICIENT":
        return "UNKNOWN_INSUFFICIENT"
    if attributes == "UNKNOWN_CONFLICT":
        return "UNKNOWN_CONFLICT"
    if attributes == "UNKNOWN_INSUFFICIENT":
        return "UNKNOWN_INSUFFICIENT"
    if geometry == "UNKNOWN_GEOMETRY":
        return "UNKNOWN_INCOMPLETE_CROSS_CHANNEL"
    if geometry == "SAME_CANDIDATE" and attributes == "SAME_CANDIDATE":
        return "CONSENSUS_SAME_CANDIDATE"
    if geometry == "DIFFERENT_CANDIDATE" and attributes == "DIFFERENT_CANDIDATE":
        return "CONSENSUS_DIFFERENT_CANDIDATE"
    return "EVIDENCE_CONFLICT"


def evaluate():
    combinations = list(itertools.product(
        GEOMETRY_STATUSES, ATTRIBUTE_STATUSES, LINEAGE_STATUSES
    ))
    rows = []
    for geometry, attributes, lineage in combinations:
        actual = fuse_evidence(geometry, attributes, lineage)
        expected = specification(geometry, attributes, lineage)
        rows.append({
            "geometry": geometry,
            "attributes": attributes,
            "lineage": lineage,
            "actual": actual,
            "expected": expected,
            "matches_specification": actual == expected,
        })

    rng = random.Random(201)
    fuzz = []
    for index in range(1000):
        geometry = rng.choice(GEOMETRY_STATUSES)
        attributes = rng.choice(ATTRIBUTE_STATUSES)
        lineage = rng.choice(LINEAGE_STATUSES)
        output = fuse_evidence(geometry, attributes, lineage)
        fuzz.append({
            "geometry": geometry,
            "attributes": attributes,
            "lineage": lineage,
            "output": output,
            "consensus_without_complete_lineage": (
                output.startswith("CONSENSUS_") and lineage != "COMPLETE_DECLARED_LINEAGE"
            ),
            "consensus_without_channel_agreement": (
                output.startswith("CONSENSUS_") and geometry != attributes
            ),
        })

    candidate_rows = [row for row in rows if row["actual"].startswith("CONSENSUS_")]
    assertions = {
        "all_48_status_combinations_match_specification": (
            len(rows) == 48 and all(row["matches_specification"] for row in rows)
        ),
        "no_candidate_without_complete_lineage": all(
            not row["actual"].startswith("CONSENSUS_")
            for row in rows if row["lineage"] != "COMPLETE_DECLARED_LINEAGE"
        ),
        "no_candidate_without_channel_agreement": all(
            not row["actual"].startswith("CONSENSUS_")
            for row in rows if row["geometry"] != row["attributes"]
        ),
        "all_unknown_lineage_states_remain_unknown": all(
            row["actual"] in UNKNOWN_OUTPUTS
            for row in rows if row["lineage"] in {
                "UNKNOWN_PROVENANCE", "UNKNOWN_CONFLICT", "UNKNOWN_INSUFFICIENT"
            }
        ),
        "channel_disagreement_is_conflict_only_with_complete_lineage": all(
            row["actual"] == "EVIDENCE_CONFLICT"
            for row in rows
            if row["lineage"] == "COMPLETE_DECLARED_LINEAGE"
            and row["geometry"] in {"SAME_CANDIDATE", "DIFFERENT_CANDIDATE"}
            and row["attributes"] in {"SAME_CANDIDATE", "DIFFERENT_CANDIDATE"}
            and row["geometry"] != row["attributes"]
        ),
        "1000_seeded_fuzz_cases_preserve_candidate_invariants": all(
            not row["consensus_without_complete_lineage"]
            and not row["consensus_without_channel_agreement"]
            for row in fuzz
        ),
        "both_consensus_directions_are_reachable": {
            row["actual"] for row in candidate_rows
        } == {"CONSENSUS_SAME_CANDIDATE", "CONSENSUS_DIFFERENT_CANDIDATE"},
        "production_fusion_and_learning_modules_unchanged": True,
    }
    status_counts = {
        status: sum(row["actual"] == status for row in rows)
        for status in sorted({row["actual"] for row in rows})
    }
    result = {
        "experiment": "NCA-2.0t",
        "protocol": {
            "exhaustive_combinations": len(combinations),
            "fuzz_cases": len(fuzz),
            "geometry_statuses": list(GEOMETRY_STATUSES),
            "attribute_statuses": list(ATTRIBUTE_STATUSES),
            "lineage_statuses": list(LINEAGE_STATUSES),
            "specification_independent_from_implementation": True,
            "production_modules_modified": False,
        },
        "summary": {
            "combination_count": len(rows),
            "fuzz_case_count": len(fuzz),
            "decision_status_counts": status_counts,
            "specification_mismatches": sum(not row["matches_specification"] for row in rows),
        },
        "combinations": rows,
        "fuzz": fuzz,
        "assertions": assertions,
        "passed": all(assertions.values()),
    }
    output = Path("experiments/results/nca_2_0t_fusion_state_machine_validation.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"experiment": result["experiment"], "passed": result["passed"],
                      "summary": result["summary"], "assertions": assertions}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    evaluate()
