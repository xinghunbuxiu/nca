"""Cross-context profiles for overlapping candidate-pair structures.

The audit compares exact occurrence geometry for candidate pairs across contexts.
It preserves every edge and provenance row and never selects a segmentation.
"""
from collections import defaultdict
from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network


OVERLAP_RELATIONS = {"partial_overlap", "containment", "same_span_competition"}


def audit_cross_context_overlap_profiles(occurrences, min_shared_subsequence=2):
    if not isinstance(occurrences, list) or not occurrences:
        raise ValueError("occurrences must be a non-empty list")
    rows = [dict(row) for row in occurrences]
    context_by_observation = {}
    surface_by_candidate = {}
    for row in rows:
        context = row.get("context")
        observation_id = row.get("observation_id")
        if not isinstance(context, str) or not context:
            raise ValueError("every occurrence needs a non-empty context")
        if not isinstance(observation_id, str) or not observation_id:
            raise ValueError("every occurrence needs an observation_id")
        candidate_id, surface = row.get("candidate_id"), row.get("surface")
        if not isinstance(candidate_id, str) or not candidate_id:
            raise ValueError("every occurrence needs a non-empty candidate_id")
        if not isinstance(surface, str) or not surface:
            raise ValueError("every occurrence needs a non-empty surface")
        known_surface = surface_by_candidate.setdefault(candidate_id, surface)
        if known_surface != surface:
            raise ValueError("one candidate_id cannot identify multiple exact surfaces")
        previous = context_by_observation.setdefault(observation_id, context)
        if previous != context:
            raise ValueError("one observation_id cannot belong to multiple contexts")

    graph = build_candidate_relationship_network(rows, min_shared_subsequence)
    by_id = {row["occurrence_id"]: row for row in graph["occurrences"]}
    grouped = defaultdict(list)
    for edge in graph["edges"]:
        if edge["relation"] not in OVERLAP_RELATIONS:
            continue
        source, target = by_id[edge["source"]], by_id[edge["target"]]
        relation = edge["relation"]
        if relation == "same_span_competition":
            candidate_pair = tuple(sorted((source["candidate_id"], target["candidate_id"])))
            offset = 0
            overlap_length = source["end"] - source["start"]
        else:
            candidate_pair = (source["candidate_id"], target["candidate_id"])
            offset = target["start"] - source["start"]
            overlap_length = max(0, min(source["end"], target["end"]) -
                                 max(source["start"], target["start"]))
        signature = (relation, candidate_pair, offset, overlap_length)
        context = source["context"]
        grouped[signature].append({
            "context": context,
            "source_occurrence_id": source["occurrence_id"],
            "target_occurrence_id": target["occurrence_id"],
            "source_observation_id": source["observation_id"],
            "target_observation_id": target["observation_id"],
            "source_candidate_id": source["candidate_id"],
            "target_candidate_id": target["candidate_id"],
            "source_surface": source["surface"],
            "target_surface": target["surface"],
            "source_span": [source["start"], source["end"]],
            "target_span": [target["start"], target["end"]],
            "offset": offset,
            "overlap_length": overlap_length,
            "provenance": edge["provenance"],
        })

    profiles = []
    pair_profiles = defaultdict(list)
    for signature, evidence_rows in sorted(grouped.items(), key=lambda item: repr(item[0])):
        relation, candidate_pair, offset, overlap_length = signature
        per_context = defaultdict(list)
        for evidence in evidence_rows:
            per_context[evidence["context"]].append(evidence)
        contexts = sorted(per_context)
        profile = {
            "relation": relation,
            "source_candidate_id": candidate_pair[0],
            "target_candidate_id": candidate_pair[1],
            "relative_start_offset": offset,
            "overlap_length": overlap_length,
            "context_count": len(contexts),
            "contexts": [{
                "context": context,
                "occurrence_pair_count": len(per_context[context]),
                "distinct_observation_count": len({
                    row["source_observation_id"] for row in per_context[context]
                }),
            } for context in contexts],
            "occurrence_pairs": sorted(evidence_rows, key=lambda row: (
                row["context"], row["source_observation_id"],
                row["source_occurrence_id"], row["target_occurrence_id"])),
            "interpretation": (
                "EXACT_OVERLAP_GEOMETRY_RECURS_IN_MULTIPLE_CONTEXTS"
                if len(contexts) > 1 else
                "OVERLAP_GEOMETRY_OBSERVED_IN_ONE_CONTEXT_ONLY"),
        }
        profiles.append(profile)
        pair_profiles[(relation, candidate_pair)].append({
            "relative_start_offset": offset,
            "overlap_length": overlap_length,
            "context_count": len(contexts),
            "contexts": contexts,
        })

    pair_summaries = []
    for (relation, candidate_pair), geometries in sorted(
            pair_profiles.items(), key=lambda item: repr(item[0])):
        pair_summaries.append({
            "relation": relation,
            "source_candidate_id": candidate_pair[0],
            "target_candidate_id": candidate_pair[1],
            "geometry_variant_count": len(geometries),
            "geometries": geometries,
            "interpretation": "MULTIPLE_GEOMETRIES_RETAINED_NO_CANONICAL_ALIGNMENT",
        })

    return {
        "schema": "NCA-SEG11-CROSS-CONTEXT-OVERLAP-PROFILES-01",
        "evidence_class": graph["evidence_class"],
        "occurrence_count": len(graph["occurrences"]),
        "overlap_edge_count": sum(len(value) for value in grouped.values()),
        "overlap_profile_count": len(profiles),
        "overlap_profiles": profiles,
        "candidate_pair_profiles": pair_summaries,
        "context_ids": sorted({row["context"] for row in graph["occurrences"]}),
        "occurrences": graph["occurrences"],
        "invariants": {
            "all_input_occurrences_preserved": len(graph["occurrences"]) == len(rows),
            "all_qualifying_overlap_edges_retained": True,
            "multiple_geometries_not_collapsed": True,
            "no_winner_or_segmentation_path": True,
            "source_provenance_retained": True,
        },
        "selection": "NONE_NO_WINNER_NO_SEGMENTATION_PATH",
        "claim_boundary": (
            "EXACT_OCCURRENCE_OVERLAP_GEOMETRY_ACROSS_CONTEXTS_ONLY_"
            "NOT_WORDHOOD_OR_SEMANTIC_EQUIVALENCE"),
    }
