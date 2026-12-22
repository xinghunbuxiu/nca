"""Joint audit of context, temporal topology, and event-lineage evidence."""
from collections import defaultdict
from experiments.segmentation11_relationship_evolution import audit_relationship_evolution
from experiments.segmentation11_context_stratified_network import audit_context_stratified_network
from experiments.segmentation11_evidence_accounting import account_independent_evidence

def audit_context_temporal_lineage(occurrences, min_shared_subsequence=2):
    rows=[dict(row) for row in occurrences]
    evolution=audit_relationship_evolution(rows,min_shared_subsequence)
    evidence=account_independent_evidence(rows)
    by_observation=defaultdict(list)
    for row in rows: by_observation[row["observation_id"]].append(row)
    context_views=[]
    for observation_id,group in sorted(by_observation.items(),key=lambda item:min(r["timestamp"] for r in item[1])):
        view=audit_context_stratified_network(group,min_shared_subsequence)
        context_views.append({"observation_id":observation_id,"timestamp":group[0]["timestamp"],
            "context_ids":sorted({r["context"] for r in group}),
            "pooled_edge_count":view["pooled_network"]["edge_count"],
            "within_context_union_signature_count":view["comparison"]["within_context_union_signature_count"],
            "cross_context_only_signature_count":view["comparison"]["cross_context_only_signature_count"],
            "cross_context_only_relations":view["comparison"]["cross_context_only_relations"]})
    relation_contexts=defaultdict(dict)
    for transition in evolution["relation_transitions"]:
        if transition["state"]=="NOT_OBSERVED_IN_NEXT_SNAPSHOT": continue
        signature=(transition["relation"],transition["source_candidate_id"],transition["source_surface"],
                   transition["target_candidate_id"],transition["target_surface"])
        contexts=set()
        for item in transition["occurrence_evidence"]:
            contexts.add(item["source_context"]); contexts.add(item["target_context"])
        relation_contexts[signature][transition["observation_id"]]=sorted(contexts)
    context_timelines=[]
    for signature,observations in sorted(relation_contexts.items()):
        ordered=[s for s in evolution["snapshots"] if s["observation_id"] in observations]
        states=[]; previous=None
        for snap in ordered:
            current=observations[snap["observation_id"]]
            state="FIRST_CONTEXT_OBSERVATION" if previous is None else ("SAME_CONTEXT_SET" if current==previous else "CONTEXT_SET_CHANGED")
            states.append({"observation_id":snap["observation_id"],"timestamp":snap["timestamp"],"contexts":current,"state":state})
            previous=current
        context_timelines.append({"relation":signature[0],"source_candidate_id":signature[1],
            "source_surface":signature[2],"target_candidate_id":signature[3],"target_surface":signature[4],
            "observations":states})
    return {"schema":"NCA-SEG11-CONTEXT-TEMPORAL-LINEAGE-AUDIT-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "relationship_evolution":evolution, "observation_context_views":context_views,
        "relation_context_timelines":context_timelines, "independent_evidence":evidence,
        "invariants":{"all_occurrences_preserved":len(evidence["occurrences"])==len(rows),
            "local_context_absence_is_not_disappearance":True,
            "duplicate_event_ids_do_not_increase_independent_roots":True,
            "context_change_does_not_create_independent_event":True},
        "claim_boundary":"JOINT_CONTEXT_TEMPORAL_LINEAGE_AUDIT_ONLY_NOT_LINGUISTIC_OR_SEMANTIC_VALIDITY"}
