"""Pairwise structural transition hypotheses across adjacent global snapshots."""
from collections import defaultdict
from itertools import product
from experiments.segmentation11_overlap_triads import audit_overlap_triads


def _shape(triad):
    return (
        tuple(triad["candidate_ids"]),
        tuple(sorted((cid, span[0], span[1] - span[0])
                     for cid, span in zip(triad["candidate_ids"], triad["normalized_spans"]))),
        tuple(sorted((span[0], span[1] - span[0]) for span in triad["normalized_spans"])),
        tuple(sorted((e["source_index"], e["target_index"], e["relation"], e["directed"])
                     for e in triad["edges"])),
    )


def _relation(source, target):
    source_ids, source_geometry, source_layout, source_edges = _shape(source)
    target_ids, target_geometry, target_layout, target_edges = _shape(target)
    a, b = set(source_ids), set(target_ids)
    intersection, union = a & b, a | b
    same_candidates, same_geometry, same_edges = a == b, source_geometry == target_geometry, source_edges == target_edges
    if same_candidates and same_geometry and same_edges:
        classification = "EXACT_STRUCTURAL_RECURRENCE"
    elif same_candidates and not same_geometry and not same_edges:
        classification = "GEOMETRY_AND_EDGE_TOPOLOGY_CHANGE"
    elif same_candidates and not same_geometry:
        classification = "GEOMETRY_ONLY_CHANGE"
    elif same_candidates:
        classification = "EDGE_TOPOLOGY_CHANGE"
    elif intersection:
        classification = "PARTIAL_CANDIDATE_OVERLAP"
    elif not intersection and source_layout == target_layout and same_edges:
        classification = "CANDIDATE_REPLACEMENT"
    else:
        classification = "UNRELATED_OR_NEW_STRUCTURE"
    return {
        "classification": classification,
        "source_motif_instance_id": "|".join(source["occurrence_ids"]),
        "target_motif_instance_id": "|".join(target["occurrence_ids"]),
        "source_observation_id": source["observation_id"],
        "target_observation_id": target["observation_id"],
        "source_context": source["context"], "target_context": target["context"],
        "source_candidate_ids": list(source_ids), "target_candidate_ids": list(target_ids),
        "candidate_intersection": sorted(intersection), "candidate_union": sorted(union),
        "candidate_intersection_count": len(intersection), "candidate_union_count": len(union),
        "candidate_jaccard": len(intersection) / len(union) if union else 1.0,
        "source_geometry": [list(x) for x in source_geometry],
        "target_geometry": [list(x) for x in target_geometry],
        "geometry_unchanged": same_geometry,
        "source_layout_geometry": [list(x) for x in source_layout],
        "target_layout_geometry": [list(x) for x in target_layout],
        "source_edges": [list(x) for x in source_edges],
        "target_edges": [list(x) for x in target_edges],
        "edge_topology_unchanged": same_edges,
        "source_timestamp": source["provenance"][0]["timestamp"],
        "target_timestamp": target["provenance"][0]["timestamp"],
        "source_provenance": source["provenance"], "target_provenance": target["provenance"],
        "interpretation_boundary": "PAIRWISE_DESCRIPTIVE_RELATION_NOT_CONFIRMED_BRANCH_IDENTITY",
    }


def audit_structural_branch_lineage(occurrences, min_shared_subsequence=2):
    if not isinstance(occurrences, list) or not occurrences:
        raise ValueError("occurrences must be a non-empty list")
    by_timestamp = defaultdict(list)
    for row in occurrences:
        timestamp = row.get("timestamp")
        if not isinstance(timestamp, str) or not timestamp:
            raise ValueError("every occurrence requires a non-empty timestamp")
        by_timestamp[timestamp].append(row)
    timestamps = sorted(by_timestamp)
    snapshots = []
    for index, timestamp in enumerate(timestamps):
        audit = audit_overlap_triads(sorted(by_timestamp[timestamp], key=lambda x: x["occurrence_id"]),
                                     min_shared_subsequence)
        snapshots.append({"snapshot_index": index, "timestamp": timestamp,
                          "motifs": sorted(audit["triads"], key=lambda x: tuple(x["occurrence_ids"]))})
    transitions = []
    for index in range(1, len(snapshots)):
        previous, current = snapshots[index - 1], snapshots[index]
        hypotheses = [_relation(a, b) for a, b in product(previous["motifs"], current["motifs"])]
        source_degrees, target_degrees = defaultdict(int), defaultdict(int)
        for h in hypotheses:
            if h["candidate_intersection_count"]:
                source_degrees[h["source_motif_instance_id"]] += 1
                target_degrees[h["target_motif_instance_id"]] += 1
        split_sources = sorted(k for k, degree in source_degrees.items() if degree > 1)
        merge_targets = sorted(k for k, degree in target_degrees.items() if degree > 1)
        for h in hypotheses:
            h["topology_hypotheses"] = []
            if h["source_motif_instance_id"] in split_sources:
                h["topology_hypotheses"].append("SOURCE_PARTICIPATES_IN_SPLIT")
            if h["target_motif_instance_id"] in merge_targets:
                h["topology_hypotheses"].append("TARGET_PARTICIPATES_IN_MERGE")
        labels = sorted({h["classification"] for h in hypotheses})
        transitions.append({
            "from_timestamp": previous["timestamp"], "to_timestamp": current["timestamp"],
            "from_snapshot_index": previous["snapshot_index"], "to_snapshot_index": current["snapshot_index"],
            "global_snapshots_are_adjacent": True,
            "source_motif_count": len(previous["motifs"]), "target_motif_count": len(current["motifs"]),
            "pairwise_hypothesis_count": len(hypotheses),
            "classification_counts": {label: sum(h["classification"] == label for h in hypotheses)
                                      for label in labels},
            "split_source_motif_instance_ids": split_sources,
            "merge_target_motif_instance_ids": merge_targets,
            "hypotheses": hypotheses,
            "absence_semantics": "ONLY_ADJACENT_GLOBAL_SNAPSHOTS_COMPARED_ABSENCE_IS_NOT_DELETION",
        })
    return {
        "schema": "NCA-SEG11-STRUCTURAL-BRANCH-LINEAGE-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE_OR_SUPPLIED_OCCURRENCES",
        "input_occurrence_count": len(occurrences), "global_timestamps": timestamps,
        "snapshot_count": len(snapshots),
        "snapshot_motif_counts": [{"timestamp": s["timestamp"], "motif_count": len(s["motifs"])}
                                  for s in snapshots],
        "transition_count": len(transitions), "transitions": transitions,
        "method": {
            "comparison": "ALL_PAIRWISE_MOTIF_INSTANCES_ACROSS_ADJACENT_GLOBAL_TIMESTAMPS",
            "candidate_similarity": "SET_INTERSECTION_UNION_AND_JACCARD_DESCRIPTIVE_ONLY",
            "geometry": "EXACT_CANDIDATE_RELATIVE_START_AND_LENGTH_TUPLES",
            "edge_topology": "EXACT_INDEXED_RELATION_AND_DIRECTION_TUPLES",
            "matching": "NO_THRESHOLD_NO_COMPOSITE_SCORE_NO_GREEDY_OR_ONE_TO_ONE_ASSIGNMENT",
        },
        "invariants": {
            "all_adjacent_snapshot_pairs_compared": len(transitions) == max(0, len(snapshots)-1),
            "all_pairwise_hypotheses_retained": all(
                t["pairwise_hypothesis_count"] == t["source_motif_count"]*t["target_motif_count"]
                for t in transitions),
            "shared_candidate_not_sufficient_for_exact_continuity": True,
            "split_and_merge_can_coexist": True,
            "no_winner_or_unique_branch_assignment": True,
            "no_segmentation_or_semantic_correctness_claim": True,
        },
        "claim_boundary": "STRUCTURAL_TRANSITION_HYPOTHESES_ONLY_NOT_BRANCH_TRUTH_OR_SEGMENTATION",
    }
