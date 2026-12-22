"""Enumerate connected three-candidate overlap motifs without adjudication.

Motifs are occurrence-level, same-observation structures. All qualifying
triads are retained; no path, winner, or linguistic interpretation is emitted.
"""
from collections import defaultdict
from itertools import combinations

from experiments.segmentation11_candidate_relationship_network import (
    build_candidate_relationship_network,
)

STRUCTURAL_RELATIONS = {"partial_overlap", "containment", "same_span_competition"}


def audit_overlap_triads(occurrences, min_shared_subsequence=2):
    if not isinstance(occurrences, list) or not occurrences:
        raise ValueError("occurrences must be a non-empty list")
    graph = build_candidate_relationship_network(occurrences, min_shared_subsequence)
    context_by_observation = {}
    for row in graph["occurrences"]:
        previous = context_by_observation.setdefault(row["observation_id"], row["context"])
        if previous != row["context"]:
            raise ValueError("one observation_id cannot belong to multiple contexts")
    rows = {row["occurrence_id"]: row for row in graph["occurrences"]}
    structural = [
        edge for edge in graph["edges"]
        if edge["relation"] in STRUCTURAL_RELATIONS
        and rows[edge["source"]]["observation_id"] == rows[edge["target"]]["observation_id"]
    ]
    edges_by_observation = defaultdict(list)
    for edge in structural:
        source = rows[edge["source"]]
        edges_by_observation[source["observation_id"]].append(edge)

    grouped = defaultdict(list)
    all_triads = []
    for observation_id, edges in sorted(edges_by_observation.items()):
        occurrence_ids = sorted({
            edge["source"] for edge in edges
        } | {
            edge["target"] for edge in edges
        })
        edge_lookup = {
            frozenset((edge["source"], edge["target"])): edge for edge in edges
        }
        for triple_ids in combinations(occurrence_ids, 3):
            triple_rows = [rows[item] for item in triple_ids]
            if len({row["candidate_id"] for row in triple_rows}) != 3:
                continue
            ordered = sorted(
                triple_rows,
                key=lambda row: (row["start"], row["end"], row["candidate_id"],
                                 row["occurrence_id"]),
            )
            ordered_ids = [row["occurrence_id"] for row in ordered]
            local_edges = []
            for left_index, right_index in combinations(range(3), 2):
                edge = edge_lookup.get(frozenset((
                    ordered_ids[left_index], ordered_ids[right_index]
                )))
                if edge:
                    local_edges.append({
                        "source_index": left_index,
                        "target_index": right_index,
                        "relation": edge["relation"],
                        "directed": edge["directed"],
                    })
            if len(local_edges) < 2:
                continue
            adjacency = {0: set(), 1: set(), 2: set()}
            for edge in local_edges:
                left, right = edge["source_index"], edge["target_index"]
                adjacency[left].add(right)
                adjacency[right].add(left)
            reached, stack = set(), [0]
            while stack:
                node = stack.pop()
                if node not in reached:
                    reached.add(node)
                    stack.extend(adjacency[node] - reached)
            if len(reached) != 3:
                continue

            origin = min(row["start"] for row in ordered)
            normalized_spans = tuple(
                (row["candidate_id"], row["start"] - origin,
                 row["end"] - row["start"])
                for row in ordered
            )
            edge_signature = tuple(sorted(
                (edge["source_index"], edge["target_index"], edge["relation"],
                 edge["directed"]) for edge in local_edges
            ))
            signature = (normalized_spans, edge_signature)
            motif_type = "TRIANGLE" if len(local_edges) == 3 else "CONNECTED_CHAIN"
            item = {
                "observation_id": observation_id,
                "context": ordered[0]["context"],
                "motif_type": motif_type,
                "candidate_ids": [row["candidate_id"] for row in ordered],
                "surfaces": [row["surface"] for row in ordered],
                "occurrence_ids": ordered_ids,
                "absolute_spans": [[row["start"], row["end"]] for row in ordered],
                "normalized_spans": [
                    [row["start"] - origin, row["end"] - origin]
                    for row in ordered
                ],
                "edges": local_edges,
                "provenance": [{
                    "occurrence_id": row["occurrence_id"],
                    "observation_id": row["observation_id"],
                    "event_id": row["event_id"],
                    "source_node_id": row["source_node_id"],
                    "timestamp": row["timestamp"],
                    "context": row["context"],
                } for row in ordered],
            }
            all_triads.append(item)
            grouped[signature].append(item)

    profiles = []
    for signature, items in sorted(grouped.items(), key=lambda pair: repr(pair[0])):
        contexts = defaultdict(list)
        for item in items:
            contexts[item["context"]].append(item)
        first = items[0]
        profiles.append({
            "motif_type": first["motif_type"],
            "candidate_ids": first["candidate_ids"],
            "surfaces": first["surfaces"],
            "normalized_spans": first["normalized_spans"],
            "edges": first["edges"],
            "context_count": len(contexts),
            "contexts": [{
                "context": context,
                "triad_occurrence_count": len(contexts[context]),
                "observation_ids": sorted({item["observation_id"]
                                           for item in contexts[context]}),
            } for context in sorted(contexts)],
            "occurrences": sorted(items, key=lambda item: (
                item["context"], item["observation_id"], item["occurrence_ids"]
            )),
            "interpretation": (
                "EXACT_THREE_CANDIDATE_TOPOLOGY_RECURS_ACROSS_CONTEXTS"
                if len(contexts) > 1 else
                "THREE_CANDIDATE_TOPOLOGY_OBSERVED_IN_ONE_CONTEXT_ONLY"
            ),
        })

    return {
        "schema": "NCA-SEG11-OVERLAP-TRIADS-01",
        "evidence_class": graph["evidence_class"],
        "input_occurrence_count": len(graph["occurrences"]),
        "occurrences": graph["occurrences"],
        "structural_edge_count": len(structural),
        "connected_triad_count": len(all_triads),
        "motif_profile_count": len(profiles),
        "motif_profiles": profiles,
        "triads": sorted(all_triads, key=lambda item: (
            item["context"], item["observation_id"], item["occurrence_ids"]
        )),
        "invariants": {
            "all_input_occurrences_preserved": len(graph["occurrences"]) == len(occurrences),
            "all_connected_three_candidate_combinations_retained":
                sum(len(profile["occurrences"]) for profile in profiles) == len(all_triads),
            "no_triad_truncation": True,
            "no_winner_or_segmentation_path": True,
            "all_triad_endpoint_provenance_retained": all(
                len(item["provenance"]) == 3 for item in all_triads
            ),
        },
        "selection": "NONE_ALL_CONNECTED_TRIADS_RETAINED",
        "claim_boundary": (
            "SAME_OBSERVATION_THREE_CANDIDATE_OVERLAP_TOPOLOGY_ONLY_"
            "NOT_WORDHOOD_OR_SEMANTIC_VALIDITY"
        ),
    }
