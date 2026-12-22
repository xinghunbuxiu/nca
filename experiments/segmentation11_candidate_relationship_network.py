"""Non-adjudicating relationship graph over candidate occurrences.

The graph preserves occurrence-level provenance. It is a diagnostic structure,
not a segmentation, ranking, or linguistic gold standard.
"""
from __future__ import annotations

from itertools import combinations


PROVENANCE_FIELDS = ("observation_id", "event_id", "source_node_id", "timestamp", "context")


def _lcs_length(left: str, right: str) -> int:
    previous = [0] * (len(right) + 1)
    for char in left:
        current = [0]
        for index, other in enumerate(right, 1):
            current.append(previous[index - 1] + 1 if char == other else max(previous[index], current[-1]))
        previous = current
    return previous[-1]


def _validate_occurrences(occurrences: list[dict]) -> list[dict]:
    seen = set()
    normalized = []
    for row in occurrences:
        required = {"occurrence_id", "candidate_id", "surface", "start", "end", *PROVENANCE_FIELDS}
        missing = required - row.keys()
        if missing:
            raise ValueError(f"occurrence missing fields: {sorted(missing)}")
        if not row["occurrence_id"] or row["occurrence_id"] in seen:
            raise ValueError("occurrence_id must be non-empty and unique")
        seen.add(row["occurrence_id"])
        if not isinstance(row["surface"], str) or not row["surface"]:
            raise ValueError("surface must be a non-empty string")
        if not isinstance(row["start"], int) or not isinstance(row["end"], int) or row["start"] < 0 or row["end"] <= row["start"]:
            raise ValueError("span must be a non-empty half-open interval")
        if row["end"] - row["start"] != len(row["surface"]):
            raise ValueError("span length must equal surface codepoint length")
        if any(row[field] is None for field in PROVENANCE_FIELDS):
            raise ValueError("provenance fields must be present; use explicit empty strings when unknown")
        normalized.append(dict(row))
    return normalized


def build_candidate_relationship_network(occurrences: list[dict], min_shared_subsequence: int = 2) -> dict:
    """Build all qualifying pairwise relations without selecting a winner."""
    if not isinstance(min_shared_subsequence, int) or min_shared_subsequence < 1:
        raise ValueError("min_shared_subsequence must be a positive integer")
    rows = sorted(_validate_occurrences(occurrences), key=lambda row: row["occurrence_id"])
    edges = []

    def add(left: dict, right: dict, relation: str, directed: bool = False, evidence: dict | None = None):
        edges.append({
            "edge_id": f"{relation}:{left['occurrence_id']}:{right['occurrence_id']}",
            "relation": relation,
            "source": left["occurrence_id"],
            "target": right["occurrence_id"],
            "directed": directed,
            "evidence": evidence or {},
            "provenance": {
                "source_observation_id": left["observation_id"],
                "source_event_id": left["event_id"],
                "source_node_id": left["source_node_id"],
                "target_observation_id": right["observation_id"],
                "target_event_id": right["event_id"],
                "target_node_id": right["source_node_id"],
            },
        })

    for left, right in combinations(rows, 2):
        same_observation = left["observation_id"] == right["observation_id"]
        same_span = left["start"] == right["start"] and left["end"] == right["end"]
        intersection = max(0, min(left["end"], right["end"]) - max(left["start"], right["start"]))
        if same_observation:
            if same_span:
                if left["candidate_id"] != right["candidate_id"]:
                    add(left, right, "same_span_competition", evidence={"span":[left["start"],left["end"]]})
                if left["surface"] == right["surface"]:
                    add(left, right, "same_span_same_surface", evidence={"span":[left["start"],left["end"]]})
            elif intersection:
                if left["start"] <= right["start"] and left["end"] >= right["end"]:
                    add(left, right, "containment", directed=True, evidence={"outer_span":[left["start"],left["end"]],"inner_span":[right["start"],right["end"]]})
                elif right["start"] <= left["start"] and right["end"] >= left["end"]:
                    add(right, left, "containment", directed=True, evidence={"outer_span":[right["start"],right["end"]],"inner_span":[left["start"],left["end"]]})
                else:
                    spatial_left, spatial_right = sorted(
                        (left, right), key=lambda row: (row["start"], row["end"], row["occurrence_id"])
                    )
                    add(spatial_left, spatial_right, "partial_overlap", evidence={"intersection_length":intersection})
            elif left["end"] == right["start"] or right["end"] == left["start"]:
                add(left, right, "adjacency_composition", evidence={"boundary":left["end"] if left["end"] == right["start"] else right["end"]})
            else:
                add(left, right, "same_observation_cooccurrence", evidence={"gap":max(left["start"],right["start"])-min(left["end"],right["end"])})
        elif left["surface"] == right["surface"]:
            add(left, right, "same_surface_distinct_observation")
        else:
            shared = _lcs_length(left["surface"], right["surface"])
            if shared >= min_shared_subsequence:
                add(left, right, "cross_observation_shared_subsequence", evidence={"lcs_length":shared,"minimum":min_shared_subsequence})

    adjacency = {row["occurrence_id"]: set() for row in rows}
    for edge in edges:
        adjacency[edge["source"]].add(edge["target"])
        adjacency[edge["target"]].add(edge["source"])
    components = []
    unseen = set(adjacency)
    while unseen:
        root = min(unseen)
        stack, component = [root], []
        unseen.remove(root)
        while stack:
            node = stack.pop()
            component.append(node)
            for neighbor in sorted(adjacency[node] & unseen):
                unseen.remove(neighbor)
                stack.append(neighbor)
        components.append(sorted(component))

    edges.sort(key=lambda edge: (edge["relation"], edge["source"], edge["target"]))
    relation_counts = {}
    for edge in edges:
        relation_counts[edge["relation"]] = relation_counts.get(edge["relation"], 0) + 1
    return {
        "schema": "NCA-SEG11-CANDIDATE-RELATIONSHIP-NETWORK-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "node_semantics": "OCCURRENCE_LEVEL_CANDIDATE_WITH_PROVENANCE",
        "occurrences": rows,
        "edges": edges,
        "relation_counts": dict(sorted(relation_counts.items())),
        "connected_components": components,
        "selection": "NONE_NO_WINNER_NO_SEGMENTATION_PATH",
        "deduplication": "NONE_OCCURRENCES_AND_PROVENANCE_PRESERVED",
        "claim_boundary": "STRUCTURAL_RELATIONSHIP_DIAGNOSTIC_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
