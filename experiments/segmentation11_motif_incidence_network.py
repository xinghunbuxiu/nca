"""Candidate-to-motif incidence graph; shared participation is not adjudication."""
from collections import defaultdict
from itertools import combinations

from experiments.segmentation11_overlap_triads import audit_overlap_triads


def build_motif_incidence_network(occurrences, min_shared_subsequence=2):
    audit = audit_overlap_triads(occurrences, min_shared_subsequence)
    motif_nodes = []
    incidence_edges = []
    candidate_to_motifs = defaultdict(list)
    motif_to_candidates = {}

    for index, triad in enumerate(audit["triads"]):
        motif_id = "motif:" + "|".join(triad["occurrence_ids"])
        candidate_ids = list(triad["candidate_ids"])
        motif_to_candidates[motif_id] = candidate_ids
        motif_nodes.append({
            "motif_id": motif_id,
            "motif_type": triad["motif_type"],
            "candidate_ids": candidate_ids,
            "occurrence_ids": list(triad["occurrence_ids"]),
            "observation_id": triad["observation_id"],
            "context": triad["context"],
            "normalized_spans": triad["normalized_spans"],
            "edges": triad["edges"],
            "provenance": triad["provenance"],
        })
        for candidate_id in candidate_ids:
            candidate_to_motifs[candidate_id].append(motif_id)
            incidence_edges.append({
                "candidate_id": candidate_id,
                "motif_id": motif_id,
                "occurrence_id": triad["occurrence_ids"][candidate_ids.index(candidate_id)],
                "observation_id": triad["observation_id"],
                "context": triad["context"],
            })

    candidate_nodes = []
    for candidate_id in sorted(candidate_to_motifs):
        motif_ids = sorted(candidate_to_motifs[candidate_id])
        candidate_nodes.append({
            "candidate_id": candidate_id,
            "motif_degree": len(motif_ids),
            "motif_ids": motif_ids,
            "participation": (
                "SHARED_BRANCH_NODE" if len(motif_ids) >= 2 else
                "SINGLE_MOTIF_PARTICIPANT"
            ),
        })

    motif_adjacency = []
    for left, right in combinations(sorted(motif_to_candidates), 2):
        shared = sorted(set(motif_to_candidates[left]) & set(motif_to_candidates[right]))
        if shared:
            motif_adjacency.append({
                "left_motif_id": left,
                "right_motif_id": right,
                "shared_candidate_ids": shared,
                "shared_candidate_count": len(shared),
            })

    return {
        "schema": "NCA-SEG11-MOTIF-INCIDENCE-NETWORK-01",
        "evidence_class": audit["evidence_class"],
        "input_occurrence_count": audit["input_occurrence_count"],
        "candidate_node_count": len(candidate_nodes),
        "motif_instance_count": len(motif_nodes),
        "incidence_edge_count": len(incidence_edges),
        "shared_branch_candidate_count": sum(
            node["motif_degree"] >= 2 for node in candidate_nodes
        ),
        "candidate_nodes": candidate_nodes,
        "motif_nodes": motif_nodes,
        "incidence_edges": incidence_edges,
        "motif_adjacency": motif_adjacency,
        "invariants": {
            "all_triads_retained_as_distinct_motif_instances":
                len(motif_nodes) == audit["connected_triad_count"],
            "all_candidate_motif_incidence_edges_retained":
                len(incidence_edges) == 3 * len(motif_nodes),
            "no_candidate_or_motif_winner_selected": True,
            "no_motif_instance_merged_across_observations": True,
            "all_occurrence_provenance_retained": all(
                len(node["provenance"]) == 3 for node in motif_nodes
            ),
        },
        "selection": "NONE_INCIDENCE_ONLY_NO_PATH_OR_WINNER",
        "claim_boundary": (
            "CANDIDATE_TO_MOTIF_PARTICIPATION_TOPOLOGY_ONLY_"
            "NOT_WORDHOOD_OR_SEMANTIC_VALIDITY"
        ),
    }
