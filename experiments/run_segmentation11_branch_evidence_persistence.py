"""Run controlled branch recurrence and lineage-accounting fixture."""
import json
from pathlib import Path
from experiments.segmentation11_branch_evidence_persistence import audit_branch_evidence_persistence
from tests.test_segmentation11_branch_evidence_persistence import motif_rows


def main():
    rows = motif_rows("obs-1", "root-1", "source-A", "2026-12-20T00:00:00Z")
    rows += motif_rows("obs-2", "derived-1", "copy-node", "2026-12-21T00:00:00Z",
                       parent="root-1")
    rows += motif_rows("obs-3", "root-2", "source-A", "2026-12-22T00:00:00Z")
    rows += motif_rows("obs-4", "root-3", "source-B", "2026-12-23T00:00:00Z",
                       context="document")
    result = audit_branch_evidence_persistence(rows)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_branch_evidence_persistence_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Branch Evidence Persistence — Run 01", "",
        "Evidence class: project-authored controlled fixture.", "",
        "| Metric | Result |", "|---|---:|",
        f"| Occurrences | {result['input_occurrence_count']} |",
        f"| Motif instances | {result['motif_instance_count']} |",
        f"| Structural profiles | {result['structural_profile_count']} |",
    ]
    for i, profile in enumerate(result["profiles"], 1):
        lines += [
            "", f"## Structural profile {i}", "",
            f"- Instances: {profile['motif_instance_count']}",
            f"- Independent root events: {profile['independent_root_event_count']}",
            f"- Independent source nodes: {profile['independent_source_node_count']}",
            f"- Interpretation: {profile['interpretation']}",
            f"- Contexts: {', '.join(profile['contexts'])}",
        ]
    lines += [
        "", "## Boundary", "",
        "A derived replay inherits known root support and does not create a new "
        "independent root. A distinct root event from the same source increases "
        "event independence but not source diversity. A distinct root from another "
        "source increases both. Missing parents remain unresolved. Motif instances "
        "and all occurrence provenance remain intact.", "",
        "This controlled fixture validates accounting mechanics only; it does not "
        "establish natural-language boundaries, semantics, or segmentation. P2 remains blocked.", "",
    ]
    (out / "seg11_branch_evidence_persistence_01.md").write_text(
        "\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
