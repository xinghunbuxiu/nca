"""Run a fixed authored three-candidate overlap-topology fixture."""
import json
from pathlib import Path

from experiments.segmentation11_overlap_triads import audit_overlap_triads


def make_row(oid, cid, surface, start, end, obs, context):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": "2026-12-22T00:00:00Z", "context": context,
    }


def main():
    rows = [
        make_row("chat-a1", "A", "云舟海", 0, 3, "chat-1", "chat"),
        make_row("chat-b1", "B", "舟海港", 2, 5, "chat-1", "chat"),
        make_row("chat-c1", "C", "海港湾", 4, 7, "chat-1", "chat"),
        make_row("chat-a2", "A", "云舟海", 10, 13, "chat-2", "chat"),
        make_row("chat-b2", "B", "舟海港", 12, 15, "chat-2", "chat"),
        make_row("chat-c2", "C", "海港湾", 14, 17, "chat-2", "chat"),
        make_row("doc-a1", "A", "云舟海", 0, 3, "doc-1", "document"),
        make_row("doc-b1", "B", "舟海港", 1, 4, "doc-1", "document"),
        make_row("doc-c1", "C", "海港湾", 2, 5, "doc-1", "document"),
    ]
    result = audit_overlap_triads(rows)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_overlap_triads_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Three-Candidate Overlap Triads — Run 01", "",
        "Evidence: project-authored controlled fixture only.", "",
        f"Input occurrences: {result['input_occurrence_count']}.",
        f"Structural edges: {result['structural_edge_count']}.",
        f"Connected three-candidate motifs: {result['connected_triad_count']}.",
        f"Distinct motif profiles: {result['motif_profile_count']}.", "",
        "| Motif | Candidates | Contexts | Occurrences |",
        "|---|---|---:|---:|",
    ]
    for profile in result["motif_profiles"]:
        lines.append(
            f"| {profile['motif_type']} | {' → '.join(profile['candidate_ids'])} | "
            f"{profile['context_count']} | {len(profile['occurrences'])} |")
    lines += [
        "", "## Interpretation", "",
        "The audit enumerates connected triples of distinct candidate identities within "
        "one observation. Chain and triangle topologies are kept distinct; every qualifying "
        "triple and its three endpoint provenance records remain available. This is a "
        "structural diagnostic on an authored fixture, not evidence of wordhood, semantics, "
        "or a correct segmentation. No candidate is selected and no segmentation path is "
        "generated.", "",
        "Synthetic fixture only; P2 remains blocked.", "",
    ]
    (out / "seg11_overlap_triads_01.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
