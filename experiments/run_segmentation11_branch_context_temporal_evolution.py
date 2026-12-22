"""Run a controlled joint branch/context/time/lineage fixture."""
import json
from pathlib import Path
from experiments.segmentation11_branch_context_temporal_evolution import audit_branch_context_temporal_evolution


def row(obs, event, source, timestamp, context="chat", parent=None):
    result = []
    for suffix, cid, surface, start, end in (
        ("a", "A", "云舟海港", 0, 4), ("b", "B", "海港山川", 2, 6),
        ("c", "C", "山川湖泊", 4, 8),
    ):
        item = {"occurrence_id": obs + "-" + suffix, "candidate_id": cid,
                "surface": surface, "start": start, "end": end,
                "observation_id": obs, "event_id": event,
                "source_node_id": source, "timestamp": timestamp, "context": context}
        if parent:
            item["derived_from_event_id"] = parent
        result.append(item)
    return result


def main():
    rows = row("o1", "root-1", "source-A", "2026-12-20T00:00:00Z")
    rows += row("o2", "derived-1", "copy-node", "2026-12-21T00:00:00Z",
                "document", "root-1")
    rows += row("o3", "root-2", "source-A", "2026-12-22T00:00:00Z", "document")
    rows += row("o4", "root-3", "source-B", "2026-12-23T00:00:00Z", "meeting")
    result = audit_branch_context_temporal_evolution(rows)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_branch_context_temporal_evolution_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    p = result["profiles"][0]
    lines = ["# SEG-11 Branch Context Temporal Evolution — Run 01", "",
             "Evidence: project-authored controlled fixture.", "",
             f"- Structural profiles: {result['structural_profile_count']}",
             f"- Motif instances: {result['total_motif_instance_count']}",
             f"- Independent root events: {p['cumulative_independent_root_event_count']}",
             f"- Independent source nodes: {p['cumulative_independent_source_node_count']}", "",
             "| Timestamp | Contexts | Structural | Context transition | Evidence transition |",
             "|---|---|---|---|---|"]
    for s in p["snapshots"]:
        lines.append(f"| {s['timestamp']} | {', '.join(s['contexts'])} | {s['structural_status']} | {s['context_status']} | {s['evidence_status']} |")
    lines += ["", "Controlled fixture only. Context changes and derived replay do not create "
              "independent roots. Absence is not deletion. No segmentation or semantic "
              "correctness claim; P2 remains blocked.", ""]
    (out / "seg11_branch_context_temporal_evolution_01.md").write_text(
        "\\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
