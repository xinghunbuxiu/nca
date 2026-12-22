"""Multi-generation motif ancestry hypotheses with independent evidence accounting."""
from collections import defaultdict

from experiments.segmentation11_structural_branch_lineage import audit_structural_branch_lineage
from experiments.segmentation11_evidence_accounting import account_independent_evidence
from experiments.segmentation11_overlap_triads import audit_overlap_triads


def audit_structural_lineage_generations(occurrences, min_shared_subsequence=2):
    structural = audit_structural_branch_lineage(occurrences, min_shared_subsequence)
    evidence = account_independent_evidence(occurrences)

    event_lineage = evidence["event_lineage"]
    nodes = {}
    adjacency = defaultdict(list)
    incoming = defaultdict(list)
    edges = []

    grouped_rows = defaultdict(list)
    for row in occurrences:
        grouped_rows[row["timestamp"]].append(row)
    for timestamp in structural["global_timestamps"]:
        snapshot = audit_overlap_triads(
            sorted(grouped_rows[timestamp], key=lambda row: row["occurrence_id"]),
            min_shared_subsequence)
        for motif in snapshot["triads"]:
            motif_id = "|".join(motif["occurrence_ids"])
            event_ids = sorted({row["event_id"] for row in motif["provenance"]})
            roots = sorted({root for event_id in event_ids
                            for root in event_lineage[event_id]["root_event_ids"]})
            unresolved = sorted(event_id for event_id in event_ids
                                if event_lineage[event_id]["status"] in {
                                    "PARTIALLY_UNRESOLVED_LINEAGE",
                                    "UNRESOLVED_MISSING_PARENT"})
            sources = sorted({source for root in roots
                              for source in event_lineage[root]["source_node_ids"]})
            nodes[motif_id] = {
                "motif_instance_id": motif_id, "timestamp": timestamp,
                "observation_id": motif["observation_id"], "context": motif["context"],
                "candidate_ids": motif["candidate_ids"], "occurrence_ids": motif["occurrence_ids"],
                "event_ids": event_ids, "independent_root_event_ids": roots,
                "independent_source_node_ids": sources, "unresolved_event_ids": unresolved,
                "provenance": motif["provenance"],
            }

    for transition_index, transition in enumerate(structural["transitions"]):
        for hypothesis in transition["hypotheses"]:
            source_id = hypothesis["source_motif_instance_id"]
            target_id = hypothesis["target_motif_instance_id"]
            for motif_id, side in ((source_id, "source"), (target_id, "target")):
                if motif_id in nodes:
                    continue
                provenance = hypothesis[f"{side}_provenance"]
                event_ids = sorted({row["event_id"] for row in provenance})
                roots = sorted({root for event_id in event_ids
                                for root in event_lineage[event_id]["root_event_ids"]})
                unresolved = sorted(event_id for event_id in event_ids
                                    if event_lineage[event_id]["status"] in {
                                        "PARTIALLY_UNRESOLVED_LINEAGE",
                                        "UNRESOLVED_MISSING_PARENT"})
                sources = sorted({source for root in roots
                                  for source in event_lineage[root]["source_node_ids"]})
                nodes[motif_id] = {
                    "motif_instance_id": motif_id,
                    "timestamp": hypothesis[f"{side}_timestamp"],
                    "observation_id": hypothesis[f"{side}_observation_id"],
                    "context": hypothesis[f"{side}_context"],
                    "candidate_ids": hypothesis[f"{side}_candidate_ids"],
                    "occurrence_ids": [row["occurrence_id"] for row in provenance],
                    "event_ids": event_ids,
                    "independent_root_event_ids": roots,
                    "independent_source_node_ids": sources,
                    "unresolved_event_ids": unresolved,
                    "provenance": provenance,
                }
            if hypothesis["candidate_intersection_count"] == 0:
                continue
            edge = {
                "source_motif_instance_id": source_id,
                "target_motif_instance_id": target_id,
                "transition_index": transition_index,
                "classification": hypothesis["classification"],
                "candidate_intersection": hypothesis["candidate_intersection"],
                "candidate_union": hypothesis["candidate_union"],
                "candidate_jaccard": hypothesis["candidate_jaccard"],
                "source_root_event_ids": nodes[source_id]["independent_root_event_ids"],
                "target_root_event_ids": nodes[target_id]["independent_root_event_ids"],
                "shared_root_event_ids": sorted(
                    set(nodes[source_id]["independent_root_event_ids"])
                    & set(nodes[target_id]["independent_root_event_ids"])),
                "new_target_root_event_ids": sorted(
                    set(nodes[target_id]["independent_root_event_ids"])
                    - set(nodes[source_id]["independent_root_event_ids"])),
                "unresolved_source_event_ids": nodes[source_id]["unresolved_event_ids"],
                "unresolved_target_event_ids": nodes[target_id]["unresolved_event_ids"],
                "relation_semantics": "CANDIDATE_OVERLAP_POSSIBLE_LINEAGE_NOT_CONFIRMED_CAUSAL_DESCENT",
            }
            edges.append(edge)
            adjacency[source_id].append(target_id)
            incoming[target_id].append(source_id)

    timestamps = structural["global_timestamps"]
    node_rows = []
    path_count_by_node = {}
    seeds_by_node = {}
    ancestors_by_node = {}
    min_depth_by_node = {}
    max_depth_by_node = {}
    for timestamp in timestamps:
        current_nodes = sorted(node_id for node_id, node in nodes.items()
                               if node["timestamp"] == timestamp)
        for node_id in current_nodes:
            predecessors = sorted(incoming[node_id])
            if not predecessors:
                path_count = 1
                seeds = {node_id}
                ancestors = set()
                min_depth = max_depth = 0
            else:
                path_count = sum(path_count_by_node[parent] for parent in predecessors)
                seeds = set().union(*(seeds_by_node[parent] for parent in predecessors))
                ancestors = set(predecessors)
                for parent in predecessors:
                    ancestors.update(ancestors_by_node[parent])
                min_depth = min(min_depth_by_node[parent] + 1 for parent in predecessors)
                max_depth = max(max_depth_by_node[parent] + 1 for parent in predecessors)
            path_count_by_node[node_id] = path_count
            seeds_by_node[node_id] = seeds
            ancestors_by_node[node_id] = ancestors
            min_depth_by_node[node_id] = min_depth
            max_depth_by_node[node_id] = max_depth
            row = dict(nodes[node_id])
            row.update({
                "predecessor_motif_instance_ids": predecessors,
                "possible_ancestor_motif_instance_ids": sorted(ancestors),
                "lineage_seed_motif_instance_ids": sorted(seeds),
                "candidate_overlap_path_count": path_count,
                "minimum_generation_depth_from_seed": min_depth,
                "maximum_generation_depth_from_seed": max_depth,
                "ancestry_status": (
                    "MULTIPLE_POSSIBLE_ANCESTORS" if len(ancestors) > 1 else
                    "ONE_POSSIBLE_ANCESTOR" if ancestors else
                    "NEW_OR_UNLINKED_LINEAGE_SEED"),
            })
            node_rows.append(row)

    for node in node_rows:
        node["descendant_motif_instance_ids"] = sorted(
            target for source, targets in adjacency.items()
            if source == node["motif_instance_id"] for target in targets)

    return {
        "schema": "NCA-SEG11-STRUCTURAL-LINEAGE-GENERATIONS-01",
        "evidence_class": structural["evidence_class"],
        "input_occurrence_count": len(occurrences),
        "global_timestamps": timestamps,
        "motif_node_count": len(nodes),
        "candidate_overlap_edge_count": len(edges),
        "motif_nodes": node_rows,
        "candidate_overlap_edges": edges,
        "evidence_accounting": {
            "unique_event_count": evidence["totals"]["unique_event_count"],
            "independent_root_event_count": evidence["totals"]["independent_root_event_count"],
            "unresolved_event_count": evidence["totals"]["unresolved_event_count"],
            "independent_root_event_ids": sorted(
                event_id for event_id, item in event_lineage.items()
                if item["status"] == "ROOT_EVENT"),
        },
        "method": {
            "lineage_edges": "NON_EMPTY_CANDIDATE_INTERSECTION_ONLY",
            "path_count": "ALL_DIRECTED_ADJACENT_SNAPSHOT_PATHS_COUNTED_BY_DYNAMIC_PROGRAMMING",
            "merge": "PREDECESSOR_PATH_COUNTS_SUMMED_WITHOUT_SELECTING_ONE_PARENT",
            "new_seed": "NODE_WITH_NO_CANDIDATE_OVERLAP_PREDECESSOR_STARTS_A_NEW_POSSIBLE_LINEAGE",
            "evidence": "ROOT_EVENT_LINEAGE_DAG_ACCOUNTED_INDEPENDENTLY_FROM_MOTIF_TOPOLOGY",
        },
        "invariants": {
            "all_candidate_overlap_hypotheses_preserved": len(edges) == sum(
                h["candidate_intersection_count"] > 0
                for transition in structural["transitions"]
                for h in transition["hypotheses"]),
            "all_motif_nodes_retained": len(node_rows) == sum(
                row["motif_count"] for row in structural["snapshot_motif_counts"]),
            "root_evidence_not_multiplied_by_motif_path_count": True,
            "unresolved_lineage_remains_visible": True,
            "no_unique_ancestor_or_branch_winner": True,
        },
        "claim_boundary": (
            "MULTI_GENERATION_CANDIDATE_OVERLAP_ANCESTRY_HYPOTHESES_ONLY_"
            "NOT_CAUSAL_BRANCH_IDENTITY_OR_SEGMENTATION_CORRECTNESS"),
    }
