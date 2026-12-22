"""Run a fixed chain/triangle/chain temporal motif fixture."""
import json
from pathlib import Path

from experiments.segmentation11_overlap_triad_evolution import audit_overlap_triad_evolution


def row(oid, cid, surface, start, end, obs, context, timestamp):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": timestamp, "context": context,
    }


def main():
    rows = [
        row("a1", "A", "云舟海", 0, 3, "o1", "chat", "2026-12-01T00:00:00Z"),
        row("b1", "B", "舟海港", 2, 5, "o1", "chat", "2026-12-01T00:00:00Z"),
        row("c1", "C", "海港湾", 4, 7, "o1", "chat", "2026-12-01T00:00:00Z"),
        row("a2", "A", "云舟海", 0, 3, "o2", "document", "2026-12-02T00:00:00Z"),
        row("b2", "B", "舟海港", 1, 4, "o2", "document", "2026-12-02T00:00:00Z"),
        row("c2", "C", "海港湾", 2, 5, "o2", "document", "2026-12-02T00:00:00Z"),
        row("a3", "A", "云舟海", 0, 3, "o3", "meeting", "2026-12-03T00:00:00Z"),
        row("b3", "B", "舟海港", 2, 5, "o3", "meeting", "2026-12-03T00:00:00Z"),
        row("c3", "C", "海港湾", 4, 7, "o3", "meeting", "2026-12-03T00:00:00Z"),
    ]
    result = audit_overlap_triad_evolution(rows)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_overlap_triad_evolution_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Overlap Triad Evolution — Run 01", "",
        "Evidence: project-authored controlled temporal fixture.", "",
        f"Snapshots: {result['snapshot_count']}.",
        f"Distinct motif signatures: {result['motif_signature_count']}.",
        f"Observed triad instances: {sum(item['triad_count'] for item in result['timeline'])}.", "",
        "| Timestamp | Contexts | Triads |",
        "|---|---|---:|",
    ]
    for item in result["timeline"]:
        lines.append(f"| {item['timestamp']} | {', '.join(item['context_ids'])} | {item['triad_count']} |")
    lines += [
        "", "## Evolution", "",
        "The fixture presents a chain, then a triangle, then the chain again after an "
        "intervening snapshot. Re-observation after a gap is recorded as recurrence, not "
        "continuous persistence. Missing a motif in a snapshot is not treated as deletion. "
        "All triad instances and endpoint provenance are retained.", "",
        "No winner, segmentation path, wordhood, or semantic conclusion is produced. "
        "Synthetic fixture only; P2 remains blocked.", "",
    ]
    (out / "seg11_overlap_triad_evolution_01.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
