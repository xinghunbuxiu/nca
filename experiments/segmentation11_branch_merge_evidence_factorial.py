"""Event-lineage factorial over a fixed split/merge motif topology."""
from copy import deepcopy

from experiments.segmentation11_branch_merge_factorial import build_branch_merge_factorial_fixture
from experiments.segmentation11_structural_lineage_generations import audit_structural_lineage_generations


def build_event_lineage_variant(kind):
    if kind not in {"baseline", "independent_branch", "derived_branch", "unresolved_branch"}:
        raise ValueError("unknown event-lineage variant")
    rows = deepcopy(build_branch_merge_factorial_fixture())
    branch_event = {
        "baseline": "event-B3",
        "independent_branch": "event-B3-independent",
        "derived_branch": "event-B3-derived",
        "unresolved_branch": "event-B3-unresolved",
    }[kind]
    for row in rows:
        if kind == "baseline":
            continue
        if row["observation_id"] == "B3":
            row["event_id"] = branch_event
            row["source_node_id"] = f"source-{branch_event}"
            row.pop("derived_from_event_ids", None)
            if kind == "derived_branch":
                row["derived_from_event_ids"] = ["event-A0"]
            elif kind == "unresolved_branch":
                row["derived_from_event_ids"] = ["missing-parent-event"]
        elif row["observation_id"] == "C0":
            parents = ["event-B1", "event-B2", branch_event]
            row["derived_from_event_ids"] = parents
    return rows


def run_event_lineage_factorial():
    output = {}
    for kind in ("baseline", "independent_branch", "derived_branch", "unresolved_branch"):
        result = audit_structural_lineage_generations(build_event_lineage_variant(kind))
        nodes = {row["observation_id"]: row for row in result["motif_nodes"]}
        output[kind] = {
            "audit": result,
            "final_root_event_ids": nodes["E0"]["independent_root_event_ids"],
            "final_unresolved_event_ids": nodes["E0"]["unresolved_event_ids"],
            "independent_root_event_count": result["evidence_accounting"]["independent_root_event_count"],
            "unresolved_event_count": result["evidence_accounting"]["unresolved_event_count"],
            "final_path_count": nodes["E0"]["candidate_overlap_path_count"],
            "edge_count": result["candidate_overlap_edge_count"],
        }
    return output
