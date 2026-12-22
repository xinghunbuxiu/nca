"""Perturbation audit for the SEG-11 occurrence relationship graph."""
from __future__ import annotations

from copy import deepcopy

from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network


def _edge_signatures(graph: dict) -> list[tuple]:
    return sorted(
        (edge["relation"], edge["source"], edge["target"], edge["directed"])
        for edge in graph["edges"]
    )


def _summary(rows: list[dict]) -> dict:
    graph = build_candidate_relationship_network(rows)
    return {
        "occurrence_count": len(graph["occurrences"]),
        "edge_count": len(graph["edges"]),
        "relation_counts": graph["relation_counts"],
        "component_count": len(graph["connected_components"]),
        "unique_observation_count": len({row["observation_id"] for row in rows}),
        "unique_event_count": len({row["event_id"] for row in rows}),
        "unique_source_node_count": len({row["source_node_id"] for row in rows}),
        "edge_signatures": _edge_signatures(graph),
        "graph": graph,
    }


def run_relationship_stability_audit(occurrences: list[dict]) -> dict:
    """Compare graph behavior under order, context, duplicate, and inventory changes."""
    base_rows = deepcopy(occurrences)
    baseline = _summary(base_rows)

    reordered = _summary(list(reversed(base_rows)))
    context_changed_rows = deepcopy(base_rows)
    for row in context_changed_rows:
        row["context"] = f"perturbed::{row['context']}"
    context_changed = _summary(context_changed_rows)

    duplicate_rows = deepcopy(base_rows)
    source = next((row for row in base_rows if row["occurrence_id"] == "repeat-a"), base_rows[0])
    duplicate = deepcopy(source)
    duplicate["occurrence_id"] = f"{source['occurrence_id']}-copied-record"
    duplicate_rows.append(duplicate)
    duplicate_copy = _summary(duplicate_rows)

    inventory_rows = deepcopy(base_rows)
    competitor_source = next((row for row in base_rows if row["occurrence_id"] == "compete-a"), base_rows[0])
    competitor = deepcopy(competitor_source)
    competitor["occurrence_id"] = f"{competitor_source['occurrence_id']}-inventory-rival"
    competitor["candidate_id"] = f"{competitor_source['candidate_id']}-inventory-rival"
    inventory_rows.append(competitor)
    inventory_change = _summary(inventory_rows)

    baseline_edges = set(baseline["edge_signatures"])
    reordered_edges = set(reordered["edge_signatures"])
    context_edges = set(context_changed["edge_signatures"])
    duplicate_edges = set(duplicate_copy["edge_signatures"])
    inventory_edges = set(inventory_change["edge_signatures"])

    scenarios = {
        "input_order_permutation": {
            "edge_set_invariant": baseline_edges == reordered_edges,
            "baseline_edge_count": len(baseline_edges),
            "perturbed_edge_count": len(reordered_edges),
            "added_edges": 0,
            "removed_edges": 0,
            "unique_event_count_before": baseline["unique_event_count"],
            "unique_event_count_after": reordered["unique_event_count"],
        },
        "context_only_change": {
            "edge_set_invariant": baseline_edges == context_edges,
            "baseline_edge_count": len(baseline_edges),
            "perturbed_edge_count": len(context_edges),
            "added_edges": len(context_edges - baseline_edges),
            "removed_edges": len(baseline_edges - context_edges),
            "unique_event_count_before": baseline["unique_event_count"],
            "unique_event_count_after": context_changed["unique_event_count"],
        },
        "duplicate_record_same_event": {
            "edge_set_invariant": baseline_edges == duplicate_edges,
            "baseline_edge_count": len(baseline_edges),
            "perturbed_edge_count": len(duplicate_edges),
            "added_edges": len(duplicate_edges - baseline_edges),
            "removed_edges": len(baseline_edges - duplicate_edges),
            "unique_event_count_before": baseline["unique_event_count"],
            "unique_event_count_after": duplicate_copy["unique_event_count"],
            "occurrence_count_before": baseline["occurrence_count"],
            "occurrence_count_after": duplicate_copy["occurrence_count"],
        },
        "candidate_inventory_addition": {
            "edge_set_invariant": baseline_edges == inventory_edges,
            "baseline_edge_count": len(baseline_edges),
            "perturbed_edge_count": len(inventory_edges),
            "added_edges": len(inventory_edges - baseline_edges),
            "removed_edges": len(baseline_edges - inventory_edges),
            "unique_event_count_before": baseline["unique_event_count"],
            "unique_event_count_after": inventory_change["unique_event_count"],
        },
    }
    return {
        "schema": "NCA-SEG11-RELATIONSHIP-STABILITY-AUDIT-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "baseline": {key: value for key, value in baseline.items() if key not in {"edge_signatures", "graph"}},
        "scenarios": scenarios,
        "interpretation": {
            "order_permutation": "must not alter the graph edge set",
            "context_change": "context is retained as provenance but is not currently a relation predicate",
            "duplicate_record": "occurrence and edge counts may increase, but a repeated event_id is not a new independent event",
            "candidate_inventory": "new candidates may add competition edges; graph changes are inventory-conditional",
            "selection": "NONE_NO_WINNER_NO_SEGMENTATION_PATH",
        },
        "scenario_details": {
            "duplicate_record": {key: value for key, value in duplicate_copy.items() if key not in {"edge_signatures", "graph"}},
            "candidate_inventory": {key: value for key, value in inventory_change.items() if key not in {"edge_signatures", "graph"}},
        },
    }
