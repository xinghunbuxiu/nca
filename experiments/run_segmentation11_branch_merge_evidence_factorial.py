"""Emit branch/merge event-lineage factorial results."""
import json
from pathlib import Path

from experiments.segmentation11_branch_merge_evidence_factorial import run_event_lineage_factorial


def main():
    variants = run_event_lineage_factorial()
    summary = {}
    all_checks = True
    for name, item in variants.items():
        audit = item["audit"]
        summary[name] = {
            "edge_count": item["edge_count"],
            "final_path_count": item["final_path_count"],
            "independent_root_event_count": item["independent_root_event_count"],
            "final_root_event_ids": item["final_root_event_ids"],
            "unresolved_event_count": item["unresolved_event_count"],
            "final_unresolved_event_ids": item["final_unresolved_event_ids"],
            "all_invariants_pass": all(audit["invariants"].values()),
        }
        all_checks = all_checks and summary[name]["all_invariants_pass"]
    all_checks = all_checks and (
        summary["baseline"]["independent_root_event_count"] == 1
        and summary["independent_branch"]["independent_root_event_count"] == 2
        and summary["derived_branch"]["independent_root_event_count"] == 1
        and summary["unresolved_branch"]["independent_root_event_count"] == 1
        and summary["unresolved_branch"]["unresolved_event_count"] > 0
        and all(item["edge_count"] == 13 and item["final_path_count"] == 8 for item in summary.values())
    )
    payload = {
        "schema": "NCA-SEG11-BRANCH-MERGE-EVENT-LINEAGE-FACTORIAL-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "topology": "FIXED_13_EDGES_8_FINAL_STRUCTURAL_PATHS",
        "variants": summary,
        "all_checks_pass": all_checks,
        "claim_boundary": "EVENT_LINEAGE_ACCOUNTING_STRESS_ONLY_NOT_NATURAL_LANGUAGE_VALIDATION",
    }
    output = Path("experiments/results")
    output.mkdir(parents=True, exist_ok=True)
    (output / "seg11_branch_merge_evidence_factorial_01.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Branch/Merge Event-Lineage Factorial — Results 01", "",
        "Evidence class: project-authored controlled fixture only.", "",
        "| Variant | Roots | Unresolved events | Final paths | Edges |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, item in summary.items():
        lines.append(f"| {name} | {item['independent_root_event_count']} | {item['unresolved_event_count']} | {item['final_path_count']} | {item['edge_count']} |")
    lines += ["", "## Interpretation", "",
              "- An independent event on one branch adds one root while leaving the motif topology unchanged.",
              "- A derived event adds no root when its parent lineage is known.",
              "- A missing parent stays unresolved and is not promoted into a root.",
              "- The eight final structural routes remain eight routes in every lineage variant.",
              "", "No linguistic correctness, semantic validity, or P2 performance is established. Natural-corpus evaluation remains blocked.", ""]
    (output / "seg11_branch_merge_evidence_factorial_01.md").write_text("\n".join(lines), encoding="utf-8")
    if not all_checks:
        raise SystemExit("branch/merge event-lineage factorial failed")


if __name__ == "__main__":
    main()
