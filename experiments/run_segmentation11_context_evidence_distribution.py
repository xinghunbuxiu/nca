"""Run the authored context/evidence distribution fixture."""
import json
from pathlib import Path

from experiments.segmentation11_context_evidence_distribution import audit_context_evidence_distribution


def fixture():
    return [
        {"occurrence_id":"a1","candidate_id":"cloud","observation_id":"o1","event_id":"e1","source_node_id":"s1","context":"chat"},
        {"occurrence_id":"b1","candidate_id":"cloud","observation_id":"o2","event_id":"e1","source_node_id":"s1","context":"document"},
        {"occurrence_id":"c1","candidate_id":"cloud","observation_id":"o3","event_id":"e2","source_node_id":"s2","context":"meeting","derived_from_event_id":"e1"},
        {"occurrence_id":"d1","candidate_id":"cloud","observation_id":"o4","event_id":"e3","source_node_id":"s1","context":"meeting"},
        {"occurrence_id":"e1","candidate_id":"port","observation_id":"o1","event_id":"e1","source_node_id":"s1","context":"chat"},
        {"occurrence_id":"f1","candidate_id":"port","observation_id":"o3","event_id":"e2","source_node_id":"s2","context":"meeting","derived_from_event_id":"e1"},
    ]


def main():
    result = audit_context_evidence_distribution(fixture())
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_context_evidence_distribution_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Context Evidence Distribution — Run 01", "",
        "Evidence: project-authored controlled fixture only.", "",
        f"Occurrences: {result['global_evidence_totals']['occurrence_count']}; "
        f"unique events: {result['global_evidence_totals']['unique_event_count']}; "
        f"independent roots: {result['global_evidence_totals']['independent_root_event_count']}.", "",
        "| Candidate | Context | Occurrences | Events | Supporting roots | Direct roots | Sources | Unresolved |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in result["candidate_context_views"]:
        lines.append(f"| {item['candidate_id']} | {item['context']} | {item['occurrence_count']} | "
                     f"{item['unique_event_count']} | {item['supporting_root_event_count']} | "
                     f"{item['direct_root_event_count']} | {item['independent_source_node_count']} | "
                     f"{len(item['unresolved_event_ids'])} |")
    lines += ["", "## Interpretation", "",
        "Context views project globally resolved lineage. A derived event in a context can inherit a root observed elsewhere without being misclassified as an unresolved local event. Repeated root evidence across contexts is counted once in the candidate-wide root union. Direct root presence and inherited root support remain separate.", "",
        "Synthetic fixture only; no linguistic or semantic validity claim. No external corpus downloaded; P2 remains blocked.", ""]
    (out / "seg11_context_evidence_distribution_01.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
