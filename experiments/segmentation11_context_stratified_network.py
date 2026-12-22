"""Context-stratified projections of the pooled SEG-11 occurrence network."""
from collections import defaultdict
from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network

def _signature(edge):
    return (edge["relation"], edge["source"], edge["target"])

def audit_context_stratified_network(occurrences, min_shared_subsequence=2):
    rows = [dict(row) for row in occurrences]
    pooled = build_candidate_relationship_network(rows, min_shared_subsequence)
    by_context = defaultdict(list)
    for row in rows:
        if not isinstance(row["context"], str) or not row["context"]:
            raise ValueError("context must be a non-empty string for stratified projection")
        by_context[row["context"]].append(row)
    local_views, local_signatures = [], set()
    for context in sorted(by_context):
        graph = build_candidate_relationship_network(by_context[context], min_shared_subsequence)
        signatures = {_signature(edge) for edge in graph["edges"]}
        local_signatures.update(signatures)
        local_views.append({"context": context, "occurrence_ids": sorted(r["occurrence_id"] for r in by_context[context]),
            "occurrence_count": len(graph["occurrences"]), "edge_count": len(graph["edges"]),
            "relation_counts": graph["relation_counts"], "edge_signatures": [
                {"relation": rel, "source_occurrence_id": src, "target_occurrence_id": dst}
                for rel, src, dst in sorted(signatures)]})
    pooled_signatures = {_signature(edge) for edge in pooled["edges"]}
    if local_signatures - pooled_signatures:
        raise AssertionError("local relation union cannot exceed pooled relation inventory")
    context_by_id = {r["occurrence_id"]: r["context"] for r in rows}
    edge_by_signature = {_signature(e): e for e in pooled["edges"]}
    cross_only = []
    for rel, src, dst in sorted(pooled_signatures - local_signatures):
        edge = edge_by_signature[(rel, src, dst)]
        cross_only.append({"relation": rel, "source_occurrence_id": src, "target_occurrence_id": dst,
            "source_context": context_by_id[src], "target_context": context_by_id[dst],
            "local_view_status": "NOT_PRESENT_IN_ANY_SINGLE_CONTEXT_VIEW",
            "interpretation": "CROSS_CONTEXT_POOLED_RELATION_NOT_LOCAL_STRUCTURAL_ABSENCE",
            "provenance": edge["provenance"]})
    return {"schema": "NCA-SEG11-CONTEXT-STRATIFIED-NETWORK-01",
        "evidence_class": pooled["evidence_class"],
        "pooled_network": {"occurrence_count": len(pooled["occurrences"]), "edge_count": len(pooled["edges"]),
            "relation_counts": pooled["relation_counts"], "edge_signatures": [
                {"relation": rel, "source_occurrence_id": src, "target_occurrence_id": dst,
                 "source_context": context_by_id[src], "target_context": context_by_id[dst]}
                for rel, src, dst in sorted(pooled_signatures)]},
        "context_views": local_views, "comparison": {
            "pooled_relation_signature_count": len(pooled_signatures),
            "within_context_union_signature_count": len(local_signatures),
            "cross_context_only_signature_count": len(cross_only),
            "cross_context_only_relations": cross_only, "local_union_not_pooled_count": 0,
            "absence_policy": "NOT_IN_LOCAL_VIEW_IS_NOT_EVIDENCE_OF_STRUCTURAL_DISAPPEARANCE"},
        "occurrences": pooled["occurrences"],
        "selection": "NONE_NO_WINNER_NO_MERGE_NO_SEGMENTATION_PATH",
        "claim_boundary": "CONTEXT_VIEW_PROJECTION_ONLY_NOT_SEMANTIC_OR_LINGUISTIC_VALIDITY"}
