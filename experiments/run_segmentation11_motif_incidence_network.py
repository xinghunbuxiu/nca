"""Run a fixed shared-candidate motif branching fixture."""
import json
from pathlib import Path

from experiments.segmentation11_motif_incidence_network import build_motif_incidence_network


def row(oid, cid, surface, start, end):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": "obs-branch",
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": "2026-12-22T00:00:00Z", "context": "chat",
    }


def main():
    rows = [
        row("a", "A", "云舟海港", 0, 4),
        row("b", "B", "海港山川", 2, 6),
        row("c", "C", "山川湖泊", 4, 8),
        row("d", "D", "山川河流", 4, 8),
    ]
    result = build_motif_incidence_network(rows)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_motif_incidence_network_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Motif Incidence Network — Run 01", "",
        "Evidence: project-authored controlled fixture.", "",
        f"Candidate nodes: {result['candidate_node_count']}.",
        f"Motif instances: {result['motif_instance_count']}.",
        f"Incidence edges: {result['incidence_edge_count']}.",
        f"Shared branch candidates: {result['shared_branch_candidate_count']}.", "",
        "| Candidate | Motif degree | Participation |",
        "|---|---:|---|",
    ]
    for item in result["candidate_nodes"]:
        lines.append(f"| {item['candidate_id']} | {item['motif_degree']} | {item['participation']} |")
    lines += [
        "", "## Interpretation", "",
        "The incidence graph makes shared candidate participation explicit. A candidate "
        "connected to multiple motif instances is marked as a shared branch node; this is "
        "a topological description, not a preferred segmentation or a semantic hub. "
        "Every motif instance and occurrence provenance is retained.", "",
        "Synthetic fixture only; P2 remains blocked.", "",
    ]
    (out / "seg11_motif_incidence_network_01.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
