"""Run the fixed authored cross-context overlap fixture."""
import json
from pathlib import Path
from experiments.segmentation11_cross_context_overlap_profiles import (
    audit_cross_context_overlap_profiles,
)


def make_row(oid, cid, surface, start, end, obs, context):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": "2026-12-22T00:00:00Z", "context": context,
    }


def main():
    rows = [
        make_row("chat-a1", "cand-cloud-boat", "云舟", 0, 2, "chat-1", "chat"),
        make_row("chat-b1", "cand-boat-port", "舟港", 1, 3, "chat-1", "chat"),
        make_row("chat-a2", "cand-cloud-boat", "云舟", 2, 4, "chat-2", "chat"),
        make_row("chat-b2", "cand-boat-port", "舟港", 3, 5, "chat-2", "chat"),
        make_row("doc-a1", "cand-cloud-boat", "云舟", 0, 2, "doc-1", "document"),
        make_row("doc-b1", "cand-boat-port", "舟港", 1, 3, "doc-1", "document"),
        make_row("meet-a1", "cand-cloud-boat", "云舟", 0, 2, "meeting-1", "meeting"),
        make_row("meet-b1", "cand-boat-port", "舟港", 1, 3, "meeting-1", "meeting"),
    ]
    result = audit_cross_context_overlap_profiles(rows)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_cross_context_overlap_profiles_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    lines = [
        "# SEG-11 Cross-Context Overlap Profiles — Run 01", "",
        "Evidence: project-authored controlled fixture only.", "",
        f"Occurrences: {result['occurrence_count']}.",
        f"Overlap edges: {result['overlap_edge_count']}.",
        f"Exact geometry profiles: {result['overlap_profile_count']}.", "",
        "| Relation | Candidate pair | Offset | Overlap | Contexts | Occurrence pairs |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for item in result["overlap_profiles"]:
        pair = item["source_candidate_id"] + " → " + item["target_candidate_id"]
        lines.append(
            f"| {item['relation']} | {pair} | {item['relative_start_offset']} | "
            f"{item['overlap_length']} | {item['context_count']} | "
            f"{sum(x['occurrence_pair_count'] for x in item['contexts'])} |")
    lines += [
        "", "## Interpretation", "",
        "Exact occurrence-level overlap geometry is grouped by candidate pair and context. "
        "A repeated geometry is a structural recurrence in this controlled fixture, not "
        "evidence of wordhood, semantic equivalence, or a correct segmentation. Multiple "
        "geometries remain separate; all occurrence and source provenance is retained.",
        "", "Synthetic fixture only; P2 remains blocked.", "",
    ]
    (out / "seg11_cross_context_overlap_profiles_01.md").write_text(
        "\\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
