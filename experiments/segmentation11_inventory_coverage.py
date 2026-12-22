"""Counterfactual audit of candidate-inventory coverage on one fixed observation.

The raw occurrence set is held constant while candidate inventories vary. A relation
suppressed by an inventory view is not treated as absent from the underlying text.
"""
from __future__ import annotations

from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network


def _signature(edge, by_id):
    left = by_id[edge["source"]]
    right = by_id[edge["target"]]
    a = (left["candidate_id"], left["surface"])
    b = (right["candidate_id"], right["surface"])
    if not edge["directed"] and edge["relation"] != "partial_overlap" and b < a:
        a, b = b, a
    return (edge["relation"], a, b)


def audit_candidate_inventory_coverage(occurrences, inventory_views, min_shared_subsequence=2):
    """Compare relation topology under explicit inventory versions for fixed text."""
    if not occurrences:
        raise ValueError("at least one raw occurrence is required")
    raw_rows = [dict(row) for row in occurrences]
    observation_ids = {row.get("observation_id") for row in raw_rows}
    if len(observation_ids) != 1 or not next(iter(observation_ids)):
        raise ValueError("all raw occurrences must belong to one non-empty observation_id")
    raw_graph = build_candidate_relationship_network(raw_rows, min_shared_subsequence)
    raw_rows = raw_graph["occurrences"]
    raw_candidate_ids = sorted({row["candidate_id"] for row in raw_rows})
    raw_occurrence_ids = {row["occurrence_id"] for row in raw_rows}

    seen_view_ids = set()
    normalized_views = []
    for view in inventory_views:
        if not isinstance(view, dict):
            raise ValueError("each inventory view must be an object")
        view_id = view.get("view_id")
        version = view.get("inventory_version")
        candidate_ids = view.get("candidate_ids")
        if not isinstance(view_id, str) or not view_id or view_id in seen_view_ids:
            raise ValueError("view_id must be non-empty and unique")
        seen_view_ids.add(view_id)
        if not isinstance(version, str) or not version:
            raise ValueError("inventory_version must be a non-empty string")
        if not isinstance(candidate_ids, list) or any(not isinstance(x, str) or not x for x in candidate_ids):
            raise ValueError("candidate_ids must be a list of non-empty strings")
        if len(candidate_ids) != len(set(candidate_ids)):
            raise ValueError("candidate_ids must be unique within an inventory view")
        inventory = set(candidate_ids)
        included = [row for row in raw_rows if row["candidate_id"] in inventory]
        excluded = [row for row in raw_rows if row["candidate_id"] not in inventory]
        graph = build_candidate_relationship_network(included, min_shared_subsequence)
        by_id = {row["occurrence_id"]: row for row in included}
        signatures = {}
        for edge in graph["edges"]:
            sig = _signature(edge, by_id)
            signatures.setdefault(sig, []).append({
                "edge_id": edge["edge_id"],
                "source_occurrence_id": edge["source"],
                "target_occurrence_id": edge["target"],
                "evidence": edge["evidence"],
                "provenance": edge["provenance"],
            })
        normalized_views.append({
            "view_id": view_id,
            "inventory_version": version,
            "candidate_ids": sorted(inventory),
            "inventory_candidate_ids_not_observed": sorted(inventory - set(raw_candidate_ids)),
            "eligible_candidate_ids_observed": sorted(inventory & set(raw_candidate_ids)),
            "excluded_candidate_ids_observed": sorted(set(raw_candidate_ids) - inventory),
            "included_occurrence_ids": sorted(row["occurrence_id"] for row in included),
            "excluded_occurrences": [
                {key: value for key, value in row.items()} for row in sorted(excluded, key=lambda x: x["occurrence_id"])
            ],
            "relation_signatures": [
                {
                    "relation": sig[0],
                    "source_candidate_id": sig[1][0],
                    "source_surface": sig[1][1],
                    "target_candidate_id": sig[2][0],
                    "target_surface": sig[2][1],
                    "occurrence_evidence": values,
                }
                for sig, values in sorted(signatures.items())
            ],
            "_signature_map": signatures,
        })

    comparisons = []
    for previous, current in zip(normalized_views, normalized_views[1:]):
        previous_signatures = set(previous["_signature_map"])
        current_signatures = set(current["_signature_map"])
        added = sorted(current_signatures - previous_signatures)
        removed = sorted(previous_signatures - current_signatures)
        added_candidates = sorted(set(current["candidate_ids"]) - set(previous["candidate_ids"]))
        removed_candidates = sorted(set(previous["candidate_ids"]) - set(current["candidate_ids"]))
        comparisons.append({
            "from_view_id": previous["view_id"],
            "to_view_id": current["view_id"],
            "from_inventory_version": previous["inventory_version"],
            "to_inventory_version": current["inventory_version"],
            "added_inventory_candidate_ids": added_candidates,
            "removed_inventory_candidate_ids": removed_candidates,
            "added_relation_signatures": [
                {"relation": s[0], "source_candidate_id": s[1][0], "source_surface": s[1][1],
                 "target_candidate_id": s[2][0], "target_surface": s[2][1]}
                for s in added
            ],
            "removed_relation_signatures": [
                {"relation": s[0], "source_candidate_id": s[1][0], "source_surface": s[1][1],
                 "target_candidate_id": s[2][0], "target_surface": s[2][1]}
                for s in removed
            ],
            "state": (
                "INVENTORY_EXPANSION_REVEALS_RELATIONS" if added and added_candidates and not removed
                else "INVENTORY_RESTRICTION_SUPPRESSES_RELATIONS" if removed and removed_candidates and not added
                else "INVENTORY_VIEW_TOPOLOGY_CHANGED" if added or removed
                else "NO_RELATION_TOPOLOGY_CHANGE"
            ),
            "interpretation": "COUNTERFACTUAL_INVENTORY_COVERAGE_CHANGE_NOT_TEXTUAL_OR_SEMANTIC_CHANGE",
        })

    output_views = [{key: value for key, value in view.items() if key != "_signature_map"} for view in normalized_views]
    return {
        "schema": "NCA-SEG11-INVENTORY-COVERAGE-AUDIT-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "observation_id": next(iter(observation_ids)),
        "raw_occurrences": raw_rows,
        "inventory_views": output_views,
        "view_comparisons": comparisons,
        "totals": {
            "raw_occurrence_count": len(raw_occurrence_ids),
            "raw_candidate_identity_count": len(raw_candidate_ids),
            "inventory_view_count": len(output_views),
            "comparison_count": len(comparisons),
            "distinct_relation_signature_count_across_views": len({
                signature for view in normalized_views for signature in view["_signature_map"]
            }),
        },
        "policy": {
            "raw_observation": "HELD_CONSTANT_ACROSS_ALL_INVENTORY_VIEWS",
            "excluded_occurrence": "PRESERVED_AND_EXPLICITLY_MARKED_INELIGIBLE_FOR_VIEW",
            "inventory_member_without_occurrence": "NOT_OBSERVED_IN_RAW_TEXT_NOT_A_RELATION_NEGATIVE",
            "relation_absence": "VIEW_COVERAGE_RESULT_NOT_PROOF_OF_STRUCTURAL_DISAPPEARANCE",
            "selection": "NO_WINNER_NO_MERGE_NO_SEGMENTATION_PATH",
        },
        "claim_boundary": "COUNTERFACTUAL_CANDIDATE_INVENTORY_COVERAGE_ONLY_NOT_SEMANTIC_OR_LINGUISTIC_VALIDITY",
    }
