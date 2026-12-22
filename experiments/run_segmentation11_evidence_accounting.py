"""Run SEG-11 lineage-aware evidence accounting on a controlled fixture."""
import json
from pathlib import Path

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def fixture():
    return [
        {"occurrence_id":"root-a","candidate_id":"motif-cloud-boat","observation_id":"obs-A","event_id":"evt-A","source_node_id":"node-A","timestamp":"2026-12-01T09:00:00Z","context":"authored-root"},
        {"occurrence_id":"copy-a","candidate_id":"motif-cloud-boat","observation_id":"obs-A-copy","event_id":"evt-A","source_node_id":"node-A","timestamp":"2026-12-01T09:01:00Z","context":"authored-copy"},
        {"occurrence_id":"derived-b","candidate_id":"motif-cloud-boat","observation_id":"obs-B","event_id":"evt-B","source_node_id":"node-A","derived_from_event_id":"evt-A","timestamp":"2026-12-02T09:00:00Z","context":"authored-derived"},
        {"occurrence_id":"independent-c","candidate_id":"motif-cloud-boat","observation_id":"obs-C","event_id":"evt-C","source_node_id":"node-C","timestamp":"2026-12-03T09:00:00Z","context":"authored-independent"},
        {"occurrence_id":"unresolved-d","candidate_id":"motif-cloud-boat","observation_id":"obs-D","event_id":"evt-D","source_node_id":"node-D","derived_from_event_id":"missing-parent","timestamp":"2026-12-04T09:00:00Z","context":"authored-unresolved"},
        {"occurrence_id":"multi-parent-e","candidate_id":"motif-cloud-boat","observation_id":"obs-E","event_id":"evt-E","source_node_id":"node-E","derived_from_event_ids":["evt-A","evt-C"],"timestamp":"2026-12-05T09:00:00Z","context":"authored-multi-parent"},
    ]


def main():
    result = account_independent_evidence(fixture())
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_evidence_accounting_01.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# SEGMENTATION-11 Independent Evidence Accounting — Development Run 01", "",
        "**Evidence:** project-authored controlled fixture only.", "",
        f"Occurrences: {result['totals']['occurrence_count']}. Unique events: {result['totals']['unique_event_count']}.",
        f"Independent root events: {result['totals']['independent_root_event_count']}. Unresolved events: {result['totals']['unresolved_event_count']}.", "",
        "| Candidate | Occurrences | Unique events | Independent roots | Independent sources | Unresolved events |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for candidate, support in result["candidate_support"].items():
        lines.append(
            f"| {candidate} | {support['occurrence_count']} | {support['unique_event_count']} | "
            f"{support['independent_root_event_count']} | {support['independent_source_node_count']} | "
            f"{len(support['unresolved_event_ids'])} |"
        )
    lines += [
        "", "All occurrence records remain in the returned archive. Evidence support is calculated from unique root event lineages; repeated rows with the same event ID do not add independent support. Derived events resolve to all known root events across their parent DAG. Missing lineage parents remain unresolved and do not count as independent roots; if another parent path is known, that known root remains visible with a partial-unresolved status.",
        "", "This is evidence-accounting behavior on authored fixtures, not a claim about linguistic validity or independent human evidence. No natural-language corpus was downloaded; P2 remains blocked.", "",
    ]
    (out / "seg11_evidence_accounting_01.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"totals":result["totals"],"candidate_support":result["candidate_support"]},ensure_ascii=False,sort_keys=True))


if __name__ == "__main__":
    main()
