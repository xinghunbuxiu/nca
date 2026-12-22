"""Run the controlled SEG-11 branch/merge topology factorial audit."""
import json
from pathlib import Path

from experiments.segmentation11_branch_merge_factorial import build_branch_merge_factorial_fixture
from experiments.segmentation11_structural_lineage_generations import audit_structural_lineage_generations


def main():
    result = audit_structural_lineage_generations(build_branch_merge_factorial_fixture())
    nodes = {row["observation_id"]: row for row in result["motif_nodes"]}
    result["factorial_audit"] = {
        "fixture": "SPLIT_CROSS_LINK_MERGE_RESPLIT_REMERGE",
        "expected_edge_count": 13,
        "observed_edge_count": result["candidate_overlap_edge_count"],
        "path_counts": {key: nodes[key]["candidate_overlap_path_count"]
                        for key in ("A0", "A1", "A2", "B1", "B2", "B3", "C0", "D1", "D2", "E0")},
        "final_root_event_ids": nodes["E0"]["independent_root_event_ids"],
        "final_ancestor_count": len(nodes["E0"]["possible_ancestor_motif_instance_ids"]),
        "all_checks_pass": (
            result["candidate_overlap_edge_count"] == 13
            and nodes["E0"]["candidate_overlap_path_count"] == 8
            and nodes["E0"]["independent_root_event_ids"] == ["event-A0"]
            and len(nodes["E0"]["possible_ancestor_motif_instance_ids"]) == 9
            and all(result["invariants"].values())
        ),
    }
    output = Path("experiments/results")
    output.mkdir(parents=True, exist_ok=True)
    (output / "seg11_branch_merge_factorial_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Branch/Merge Factorial — Results 01", "",
        "Evidence class: project-authored controlled fixture only.", "",
        "| Metric | Result |", "|---|---:|",
        f"| Global snapshots | {len(result['global_timestamps'])} |",
        f"| Motif instances | {result['motif_node_count']} |",
        f"| Candidate-overlap edges | {result['candidate_overlap_edge_count']} |",
        f"| Final structural paths | {nodes['E0']['candidate_overlap_path_count']} |",
        f"| Final possible ancestors | {len(nodes['E0']['possible_ancestor_motif_instance_ids'])} |",
        f"| Independent root events | {result['evidence_accounting']['independent_root_event_count']} |",
        "", "## Path counts", "",
    ]
    for name, count in result["factorial_audit"]["path_counts"].items():
        lines.append(f"- {name}: {count}")
    lines += ["", "## Claim boundary", "",
              "This validates bookkeeping over an authored candidate-overlap graph only. "
              "Eight structural routes remain eight routes, not eight independent evidence units. "
              "No natural-language segmentation correctness or causal branch identity is established; P2 remains blocked.", ""]
    (output / "seg11_branch_merge_factorial_01.md").write_text("\n".join(lines), encoding="utf-8")
    if not result["factorial_audit"]["all_checks_pass"]:
        raise SystemExit("branch/merge factorial audit failed")


if __name__ == "__main__":
    main()
