"""Run adversarial event-lineage edge adjudication fixtures."""
import json
from pathlib import Path

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def row(occurrence, event, source, parents=None):
    value = {"occurrence_id": occurrence, "candidate_id": "candidate-A",
             "observation_id": occurrence, "event_id": event, "source_node_id": source}
    if parents is not None:
        value["derived_from_event_ids"] = parents
    return value


def main():
    cases = {
        "multi_parent_merge": [row("o1", "root-A", "source-A"), row("o2", "root-B", "source-B"), row("o3", "merge-C", "source-C", ["root-A", "root-B"])],
        "cross_source_relay_chain": [row("o1", "root-A", "source-A"), row("o2", "relay-B", "source-B", ["root-A"]), row("o3", "relay-C", "source-C", ["relay-B"])],
        "cyclic_parent_graph": [row("o1", "event-A", "source-A", ["event-B"]), row("o2", "event-B", "source-B", ["event-A"]), row("o3", "event-C", "source-C", ["event-A"])],
        "conflicting_parent_declarations": [row("o1", "root-A", "source-A"), row("o2", "root-B", "source-B"), row("o3", "derived-C", "source-C", ["root-A"]), row("o4", "derived-C", "source-C", ["root-B"])],
    }
    results = {name: account_independent_evidence(rows) for name, rows in cases.items()}
    checks = {
        "merge_keeps_two_roots": results["multi_parent_merge"]["candidate_support"]["candidate-A"]["independent_root_event_count"] == 2,
        "relay_keeps_one_root": results["cross_source_relay_chain"]["candidate_support"]["candidate-A"]["independent_root_event_count"] == 1,
        "cycle_not_promoted": results["cyclic_parent_graph"]["totals"]["independent_root_event_count"] == 0 and results["cyclic_parent_graph"]["totals"]["cyclic_event_count"] == 2,
        "conflict_not_promoted": results["conflicting_parent_declarations"]["totals"]["conflicting_parent_declaration_event_count"] == 1,
    }
    payload = {
        "schema": "NCA-SEG11-LINEAGE-EDGE-ADJUDICATION-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "cases": {name: {
            "root_event_ids": value["candidate_support"]["candidate-A"]["independent_root_event_ids"],
            "root_source_node_ids": value["candidate_support"]["candidate-A"]["independent_source_node_ids"],
            "observed_source_node_ids": value["candidate_support"]["candidate-A"]["observed_source_node_ids"],
            "derived_event_source_node_ids": value["candidate_support"]["candidate-A"]["derived_event_source_node_ids"],
            "unresolved_event_ids": value["candidate_support"]["candidate-A"]["unresolved_event_ids"],
            "lineage_statuses": {key: item["status"] for key, item in value["event_lineage"].items()},
            "cyclic_event_count": value["totals"]["cyclic_event_count"],
            "conflicting_parent_declaration_event_count": value["totals"]["conflicting_parent_declaration_event_count"],
        } for name, value in results.items()},
        "checks": checks, "all_checks_pass": all(checks.values()),
        "claim_boundary": "CONTROLLED_LINEAGE_ACCOUNTING_STRESS_ONLY_NOT_NATURAL_LANGUAGE_VALIDATION",
    }
    output = Path("experiments/results")
    output.mkdir(parents=True, exist_ok=True)
    (output / "seg11_lineage_edge_adjudication_01.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# SEG-11 Lineage Edge Adjudication — Results 01", "", "Evidence class: project-authored controlled fixtures only.", "", "| Case | Roots | Unresolved | Cycles | Parent conflicts |", "|---|---:|---:|---:|---:|"]
    for name, item in payload["cases"].items():
        lines.append(f"| {name} | {len(item['root_event_ids'])} | {len(item['unresolved_event_ids'])} | {item['cyclic_event_count']} | {item['conflicting_parent_declaration_event_count']} |")
    lines += ["", "## Interpretation", "", "- Multi-parent merges union known root lineages; merge-source IDs remain observed/derived, not root sources.", "- Cross-source relays preserve every observed source while retaining the original root lineage.", "- Cycle members and descendants remain unresolved; cycle members are never promoted to roots.", "- Conflicting parent declarations remain explicit conflicts rather than being silently selected.", "", "These fixtures test provenance accounting only; they do not establish linguistic correctness or P2 performance.", ""]
    (output / "seg11_lineage_edge_adjudication_01.md").write_text("\n".join(lines), encoding="utf-8")
    if not payload["all_checks_pass"]:
        raise SystemExit("lineage edge adjudication failed")


if __name__ == "__main__":
    main()
