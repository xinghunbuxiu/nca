"""Run a controlled multilayer network and write JSON/Markdown outputs."""
import json
from pathlib import Path

from experiments.segmentation11_multilayer_structure_network import build_multilayer_structure_network


def row(oid, cid, surface, start, end, event=None, parent=None):
    item = {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": "obs-layered",
        "event_id": event or "evt-" + oid, "source_node_id": "node-" + (event or oid),
        "timestamp": "2026-12-22T00:00:00Z", "context": "chat",
    }
    if parent:
        item["derived_from_event_id"] = parent
    return item


def main():
    rows = [
        row("a", "A", "云舟海港", 0, 4, "root-a"),
        row("b", "B", "海港山川", 2, 6, "root-b"),
        row("c", "C", "山川湖泊", 4, 8, "derived-c", "root-a"),
        row("d", "D", "山川河流", 4, 8, "root-d"),
    ]
    result = build_multilayer_structure_network(rows)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_multilayer_structure_network_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Multilayer Structure Network — Run 01", "",
        "Evidence: project-authored controlled fixture.", "",
        "| Layer | Nodes / edges |",
        "|---|---:|",
    ]
    for name, values in result["nodes"].items():
        lines.append(f"| {name} nodes | {len(values)} |")
    for name, count in result["layer_edge_counts"].items():
        lines.append(f"| {name} edges | {count} |")
    lines += [
        "", f"Independent root events: {result['counts']['independent_root_events']}.",
        f"Unresolved events: {result['counts']['unresolved_events']}.", "",
        "## Interpretation", "",
        "This projection links candidate identities, exact occurrences, pairwise relation "
        "instances, triad motif instances, and event-lineage nodes. A derived event remains "
        "connected to its parent and does not become a new independent root. Missing parents "
        "remain explicit dangling references. No graph path or candidate is selected.", "",
        "Controlled authored fixture only; this does not establish natural-language "
        "segmentation or semantic correctness. P2 remains blocked.", "",
    ]
    (out / "seg11_multilayer_structure_network_01.md").write_text(
        "\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
