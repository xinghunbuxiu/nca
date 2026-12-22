"""Generate the controlled cross-candidate lineage overlap diagnostic."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_lineage_overlap import audit_candidate_lineage_overlap


def fixture():
    return [
        {"occurrence_id":"a-root","candidate_id":"candidate-A","observation_id":"obs-a","event_id":"root-1","source_node_id":"source-1","timestamp":"2026-12-01T00:00:00Z","context":"branch-A-root"},
        {"occurrence_id":"b-root","candidate_id":"candidate-B","observation_id":"obs-b","event_id":"root-1","source_node_id":"source-1","timestamp":"2026-12-02T00:00:00Z","context":"branch-B-shared-root"},
        {"occurrence_id":"a-derived","candidate_id":"candidate-A","observation_id":"obs-c","event_id":"derived-a","source_node_id":"source-a","derived_from_event_id":"root-1","timestamp":"2026-12-03T00:00:00Z","context":"branch-A-derived"},
        {"occurrence_id":"b-derived","candidate_id":"candidate-B","observation_id":"obs-d","event_id":"derived-b","source_node_id":"source-b","derived_from_event_id":"root-1","timestamp":"2026-12-04T00:00:00Z","context":"branch-B-derived"},
        {"occurrence_id":"b-independent","candidate_id":"candidate-B","observation_id":"obs-e","event_id":"root-2","source_node_id":"source-2","timestamp":"2026-12-05T00:00:00Z","context":"branch-B-independent"},
        {"occurrence_id":"b-partial","candidate_id":"candidate-B","observation_id":"obs-f","event_id":"partial","source_node_id":"source-f","derived_from_event_ids":["root-1","missing-root"],"timestamp":"2026-12-06T00:00:00Z","context":"branch-B-partial"},
    ]


def main():
    result = audit_candidate_lineage_overlap(fixture())
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_candidate_lineage_overlap_01.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# SEGMENTATION-11 Candidate Lineage Overlap — Results 01", "",
        "**Evidence class:** project-authored controlled fixture only.", "",
        f"- Occurrences: {result['totals']['occurrence_count']}",
        f"- Unique events: {result['totals']['unique_event_count']}",
        f"- Global unique root events: {result['totals']['global_unique_root_event_count']}",
        f"- Roots shared across candidates: {result['totals']['root_events_shared_across_candidates']}",
        f"- Cross-candidate event memberships: {result['totals']['cross_candidate_event_count']}", "",
        "| Candidate | Local root memberships | Unresolved events |",
        "|---|---:|---:|",
    ]
    for cid, support in result["candidate_support"].items():
        lines.append(f"| {cid} | {support['independent_root_event_count']} | {len(support['unresolved_event_ids'])} |")
    lines += ["", "Candidate-local root membership is intentionally not additive: the same root event can support multiple competing candidate structures, but remains one global root event. Derived branches inherit the same root identity. A partially unresolved branch retains any known root while exposing the unresolved event separately. No combined candidate score, ranking, or winner is produced.",
        "", "This fixture tests accounting and provenance mechanics only. It does not establish candidate quality, wordhood, semantic validity, or segmentation accuracy. No natural-language corpus was downloaded; P2 remains blocked.", ""]
    (out / "seg11_candidate_lineage_overlap_01.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"totals": result["totals"], "invariants": result["invariants"]}, sort_keys=True))


if __name__ == "__main__":
    main()
