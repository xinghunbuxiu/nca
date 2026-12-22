"""Occurrence-first multilayer graph joining candidates, relations, motifs and lineage.

This is a lossless projection for inspection. It does not infer a segmentation,
rank candidates, or treat graph degree as linguistic importance.
"""
from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network
from experiments.segmentation11_overlap_triads import audit_overlap_triads
from experiments.segmentation11_evidence_accounting import account_independent_evidence


def build_multilayer_structure_network(occurrences, min_shared_subsequence=2):
    pair_graph = build_candidate_relationship_network(occurrences, min_shared_subsequence)
    triad_audit = audit_overlap_triads(occurrences, min_shared_subsequence)
    evidence = account_independent_evidence(occurrences)

    candidate_nodes = {}
    occurrence_nodes = {}
    event_nodes = {}
    edges = []

    for row in pair_graph["occurrences"]:
        oid = row["occurrence_id"]
        cid = row["candidate_id"]
        eid = row["event_id"]
        candidate_nodes.setdefault(cid, {
            "node_id": "candidate:" + cid,
            "candidate_id": cid,
        })
        occurrence_nodes[oid] = {
            "node_id": "occurrence:" + oid,
            "occurrence_id": oid,
            "candidate_id": cid,
            "observation_id": row["observation_id"],
            "event_id": eid,
            "source_node_id": row["source_node_id"],
            "timestamp": row["timestamp"],
            "context": row["context"],
            "surface": row["surface"],
            "span": [row["start"], row["end"]],
        }
        event_nodes.setdefault(eid, {
            "node_id": "event:" + eid,
            "event_id": eid,
            **evidence["event_lineage"][eid],
        })
        edges.append({
            "edge_id": "candidate_occurrence:" + cid + ":" + oid,
            "layer": "candidate_occurrence",
            "source": "candidate:" + cid,
            "target": "occurrence:" + oid,
            "evidence_ref": oid,
        })
        edges.append({
            "edge_id": "occurrence_event:" + oid + ":" + eid,
            "layer": "occurrence_event",
            "source": "occurrence:" + oid,
            "target": "event:" + eid,
            "evidence_ref": oid,
        })

    relation_nodes = []
    for relation in pair_graph["edges"]:
        relation_id = "relation:" + relation["edge_id"]
        relation_nodes.append({
            "node_id": relation_id,
            **relation,
        })
        edges.extend([
            {
                "edge_id": relation_id + ":source",
                "layer": "occurrence_relation_endpoint",
                "source": "occurrence:" + relation["source"],
                "target": relation_id,
                "endpoint_role": "SOURCE",
                "evidence_ref": relation["source"],
            },
            {
                "edge_id": relation_id + ":target",
                "layer": "occurrence_relation_endpoint",
                "source": relation_id,
                "target": "occurrence:" + relation["target"],
                "endpoint_role": "TARGET",
                "evidence_ref": relation["target"],
            },
        ])

    motif_nodes = []
    for triad in triad_audit["triads"]:
        motif_id = "motif:" + "|".join(triad["occurrence_ids"])
        motif_nodes.append({
            "node_id": motif_id,
            "motif_type": triad["motif_type"],
            "candidate_ids": triad["candidate_ids"],
            "occurrence_ids": triad["occurrence_ids"],
            "observation_id": triad["observation_id"],
            "context": triad["context"],
            "normalized_spans": triad["normalized_spans"],
            "edges": triad["edges"],
            "provenance": triad["provenance"],
        })
        for oid in triad["occurrence_ids"]:
            edges.append({
                "edge_id": motif_id + ":member:" + oid,
                "layer": "occurrence_motif",
                "source": "occurrence:" + oid,
                "target": motif_id,
                "evidence_ref": oid,
            })

    lineage_edges = []
    for eid, event in sorted(evidence["event_lineage"].items()):
        for parent in event["parent_event_ids"]:
            lineage_edges.append({
                "edge_id": "event_parent:" + eid + ":" + parent,
                "layer": "event_lineage",
                "source": "event:" + parent,
                "target": "event:" + eid,
                "parent_status": (
                    "RESOLVED" if parent in evidence["event_lineage"]
                    else "MISSING_PARENT"
                ),
            })
    edges.extend(lineage_edges)

    layer_counts = {}
    for edge in edges:
        layer_counts[edge["layer"]] = layer_counts.get(edge["layer"], 0) + 1

    return {
        "schema": "NCA-SEG11-MULTILAYER-STRUCTURE-NETWORK-01",
        "evidence_class": pair_graph["evidence_class"],
        "nodes": {
            "candidate": sorted(candidate_nodes.values(), key=lambda x: x["candidate_id"]),
            "occurrence": sorted(occurrence_nodes.values(), key=lambda x: x["occurrence_id"]),
            "relation": sorted(relation_nodes, key=lambda x: x["node_id"]),
            "motif": sorted(motif_nodes, key=lambda x: x["node_id"]),
            "event": sorted(event_nodes.values(), key=lambda x: x["event_id"]),
        },
        "edges": sorted(edges, key=lambda x: x["edge_id"]),
        "layer_edge_counts": dict(sorted(layer_counts.items())),
        "counts": {
            "candidate_nodes": len(candidate_nodes),
            "occurrence_nodes": len(occurrence_nodes),
            "relation_nodes": len(relation_nodes),
            "motif_nodes": len(motif_nodes),
            "event_nodes": len(event_nodes),
            "edges": len(edges),
            "independent_root_events": evidence["totals"]["independent_root_event_count"],
            "unresolved_events": evidence["totals"]["unresolved_event_count"],
        },
        "invariants": {
            "all_input_occurrences_preserved":
                len(occurrence_nodes) == len(occurrences),
            "all_pairwise_relations_preserved":
                len(relation_nodes) == len(pair_graph["edges"]),
            "all_triads_preserved":
                len(motif_nodes) == len(triad_audit["triads"]),
            "each_occurrence_links_to_candidate_and_event":
                sum(edge["layer"] == "candidate_occurrence" for edge in edges) == len(occurrences)
                and sum(edge["layer"] == "occurrence_event" for edge in edges) == len(occurrences),
            "each_relation_has_two_endpoint_links":
                sum(edge["layer"] == "occurrence_relation_endpoint" for edge in edges)
                == 2 * len(relation_nodes),
            "each_motif_has_three_occurrence_links":
                sum(edge["layer"] == "occurrence_motif" for edge in edges)
                == 3 * len(motif_nodes),
            "lineage_parent_links_include_missing_parent_refs":
                len(lineage_edges) == sum(
                    len(item["parent_event_ids"])
                    for item in evidence["event_lineage"].values()
                ),
            "no_winner_or_segmentation_path": True,
        },
        "independence_policy": evidence["independence_policy"],
        "claim_boundary": (
            "LOSSLESS_MULTILAYER_STRUCTURAL_AND_EVENT_LINEAGE_PROJECTION_ONLY_"
            "NOT_WORDHOOD_SEMANTIC_VALIDITY_OR_SEGMENTATION"
        ),
    }
