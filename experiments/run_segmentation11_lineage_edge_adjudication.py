"""Run expanded adversarial lineage-accounting fixtures."""
import json
from pathlib import Path

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def row(occurrence, event, source, parents=None):
    value = {
        "occurrence_id": occurrence,
        "candidate_id": "candidate-A",
        "observation_id": occurrence,
        "event_id": event,
        "source_node_id": source,
    }
    if parents is not None:
        value["derived_from_event_ids"] = parents
    return value


def main():
    cases = {
        "known_root_plus_missing_parent": [
            row("1", "A", "sa"), row("2", "B", "sb", ["A", "missing"])
        ],
        "conflict_descendant": [
            row("1", "A", "sa"), row("2", "B", "sb"),
            row("3", "C", "sc", ["A"]), row("4", "C", "sc", ["B"]),
            row("5", "D", "sd", ["C"])
        ],
        "root_merged_with_cycle": [
            row("1", "A", "sa"), row("2", "B", "sb", ["C"]),
            row("3", "C", "sc", ["B"]), row("4", "D", "sd", ["A", "B"])
        ],
        "two_disjoint_cycles": [
            row("1", "A", "sa", ["B"]), row("2", "B", "sb", ["A"]),
            row("3", "C", "sc", ["D"]), row("4", "D", "sd", ["C"]),
            row("5", "E", "se")
        ],
        "conflict_plus_missing_descendant": [
            row("1", "A", "sa"), row("2", "B", "sb"),
            row("3", "C", "sc", ["A"]), row("4", "C", "sc", ["B"]),
            row("5", "D", "sd", ["C", "missing"])
        ],
        "same_root_occurrence_replay": [
            row("1", "A", "sa"), row("2", "A", "sa")
        ],
        "cycle_occurrence_provenance": [
            row("1", "X", "sx", ["Y"]), row("2", "Y", "sy", ["X"])
        ],
    }
    results = {name: account_independent_evidence(items) for name, items in cases.items()}
    checks = {
        "known_root_retained": results["known_root_plus_missing_parent"]["event_lineage"]["B"]["root_event_ids"] == ["A"],
        "missing_parent_partial": results["known_root_plus_missing_parent"]["event_lineage"]["B"]["status"] == "PARTIALLY_UNRESOLVED_LINEAGE",
        "conflict_propagates": results["conflict_descendant"]["event_lineage"]["D"]["status"] == "PARTIALLY_UNRESOLVED_LINEAGE",
        "cycle_merge_partial": results["root_merged_with_cycle"]["event_lineage"]["D"]["root_event_ids"] == ["A"] and results["root_merged_with_cycle"]["event_lineage"]["D"]["status"] == "PARTIALLY_UNRESOLVED_LINEAGE",
        "disjoint_cycles_isolated": results["two_disjoint_cycles"]["totals"]["cyclic_event_count"] == 4 and results["two_disjoint_cycles"]["totals"]["independent_root_event_count"] == 1,
        "conflict_missing_not_promoted": results["conflict_plus_missing_descendant"]["event_lineage"]["D"]["root_event_ids"] == [],
        "same_event_replay_not_extra_root": results["same_root_occurrence_replay"]["candidate_support"]["candidate-A"]["occurrence_count"] == 2 and results["same_root_occurrence_replay"]["candidate_support"]["candidate-A"]["independent_root_event_count"] == 1,
        "cycle_sources_not_root_sources": results["cycle_occurrence_provenance"]["candidate_support"]["candidate-A"]["observed_source_node_ids"] == ["sx", "sy"] and results["cycle_occurrence_provenance"]["candidate_support"]["candidate-A"]["independent_source_node_ids"] == [],
    }
    payload = {
        "schema": "NCA-SEG11-LINEAGE-EDGE-ADJUDICATION-03",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "cases": {
            name: {
                "root_event_ids": value["candidate_support"]["candidate-A"]["independent_root_event_ids"],
                "root_source_node_ids": value["candidate_support"]["candidate-A"]["independent_source_node_ids"],
                "observed_source_node_ids": value["candidate_support"]["candidate-A"]["observed_source_node_ids"],
                "unresolved_event_ids": value["candidate_support"]["candidate-A"]["unresolved_event_ids"],
                "statuses": {event: item["status"] for event, item in value["event_lineage"].items()},
                "cyclic_event_count": value["totals"]["cyclic_event_count"],
            }
            for name, value in results.items()
        },
        "checks": checks,
        "all_checks_pass": all(checks.values()),
        "claim_boundary": "CONTROLLED_LINEAGE_ACCOUNTING_STRESS_ONLY_NOT_NATURAL_LANGUAGE_VALIDATION",
    }
    output = Path("experiments/results")
    output.mkdir(parents=True, exist_ok=True)
    (output / "seg11_lineage_edge_adjudication_01.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# SEG-11 Lineage Edge Adjudication — Results 03",
        "",
        "Project-authored controlled fixtures only.",
        "",
        "| Scenario | Roots | Unresolved | Cycles |",
        "|---|---:|---:|---:|",
    ]
    for name, item in payload["cases"].items():
        lines.append(f"| {name} | {len(item['root_event_ids'])} | {len(item['unresolved_event_ids'])} | {item['cyclic_event_count']} |")
    lines += [
        "",
        "## Findings",
        "",
        "- Known roots remain visible when another parent is missing; the child remains partially unresolved.",
        "- Conflicting declarations propagate unresolved status to descendants and never promote them to roots.",
        "- A merge of a valid root and a cyclic component retains the known root but remains partially unresolved.",
        "- Disjoint cycles are counted independently and do not contaminate an unrelated valid root.",
        "- Replayed occurrences and cycle source provenance remain archived without becoming independent roots or root sources.",
        "",
        "These are accounting invariants over controlled fixtures, not linguistic validation, segmentation accuracy, or P2 evidence.",
        "",
    ]
    (output / "seg11_lineage_edge_adjudication_01.md").write_text("\n".join(lines), encoding="utf-8")
    if not payload["all_checks_pass"]:
        raise SystemExit("lineage adjudication failed")


if __name__ == "__main__":
    main()
