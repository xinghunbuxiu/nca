"""Run SEG-11 relationship stability perturbations on the authored fixture."""
import json
from pathlib import Path

from experiments.run_segmentation11_candidate_relationship_network import fixture
from experiments.segmentation11_relationship_stability import run_relationship_stability_audit


def main():
    result = run_relationship_stability_audit(fixture())
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_relationship_stability_01.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# SEGMENTATION-11 Relationship Stability — Development Run 01", "",
        "**Evidence:** project-authored controlled fixture only.", "",
        "| Perturbation | Edge set invariant | Added edges | Removed edges | Unique events before → after |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, scenario in result["scenarios"].items():
        lines.append(
            f"| {name} | {scenario['edge_set_invariant']} | {scenario['added_edges']} | "
            f"{scenario['removed_edges']} | {scenario['unique_event_count_before']} → {scenario['unique_event_count_after']} |"
        )
    lines += ["", "## Interpretation", ""]
    for key, value in result["interpretation"].items():
        lines.append(f"- **{key}:** {value}")
    lines += [
        "", "A duplicate record with an existing event_id increases occurrence/edge counts but does not increase unique event count. This audit intentionally does not infer independent evidence from repeated records.",
        "Context is retained but is not yet used as a relation predicate. Adding a candidate can create new same-span competition edges; therefore graph topology is conditional on the candidate inventory.",
        "", "No natural-language corpus was downloaded. These results are engineering behavior on authored fixtures only; they do not establish linguistic validity or P2 qualification.", "",
    ]
    (out / "seg11_relationship_stability_01.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"scenarios": result["scenarios"], "baseline": result["baseline"]}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
