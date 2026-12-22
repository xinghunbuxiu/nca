"""Run the SEG-11 structural lineage sensitivity matrix on an authored fixture."""
import json
from pathlib import Path

from experiments.segmentation11_structural_lineage_sensitivity import (
    audit_structural_lineage_sensitivity,
)
from tests.test_segmentation11_structural_lineage_sensitivity import triad


def main():
    rows = (triad("s0", "2026-12-01T00:00:00Z")
            + triad("s1", "2026-12-02T00:00:00Z"))
    result = audit_structural_lineage_sensitivity(rows)
    output = Path("experiments/results")
    output.mkdir(parents=True, exist_ok=True)
    (output / "seg11_structural_lineage_sensitivity_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Structural Lineage Sensitivity — Results 01", "",
        "Evidence class: project-authored controlled fixture.", "",
        "| Scenario | Snapshots | Motif nodes | Overlap edges | Root events | Root sources | Ambiguous roots | Total paths |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, item in result["scenario_summaries"].items():
        lines.append(
            f"| {name} | {item['snapshot_count']} | {item['motif_node_count']} | "
            f"{item['candidate_overlap_edge_count']} | {item['independent_root_event_count']} | "
            f"{item['independent_root_source_count']} | {item['ambiguous_root_source_identity_count']} | "
            f"{item['total_candidate_overlap_path_count']} |")
    lines += ["", "## Contrasts", ""]
    for name, value in result["contrasts"].items():
        lines.append(f"- {name}: {value}")
    lines += ["", "## Invariants", ""]
    for name, value in result["invariants"].items():
        lines.append(f"- {'PASS' if value else 'FAIL'} — {name}")
    lines += ["", "Controlled structural sensitivity only. Candidate-overlap paths are not independent evidence. "
              "No natural-language segmentation validity is claimed; P2 remains blocked.", ""]
    (output / "seg11_structural_lineage_sensitivity_01.md").write_text(
        "\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
