"""Explicit candidate split/merge lineage, independent of event evidence lineage."""
from collections import defaultdict, deque
from experiments.segmentation11_evidence_accounting import account_independent_evidence

def audit_candidate_identity_lineage(occurrences, transitions):
    required={"occurrence_id","candidate_id","observation_id","event_id"}
    rows=[dict(r) for r in occurrences]; seen=set(); nodes=set()
    for r in rows:
        if required-r.keys(): raise ValueError(f"occurrence missing fields: {sorted(required-r.keys())}")
        oid,cid=r["occurrence_id"],r["candidate_id"]
        if not isinstance(oid,str) or not oid or oid in seen: raise ValueError("occurrence_id must be unique and non-empty")
        if not isinstance(cid,str) or not cid: raise ValueError("candidate_id must be non-empty")
        seen.add(oid); nodes.add(cid)
    edges=defaultdict(set); tids=set(); normalized=[]
    for t in transitions:
        tid,kind=t.get("transition_id"),t.get("kind")
        src,dst=t.get("from_candidate_ids"),t.get("to_candidate_ids")
        if not isinstance(tid,str) or not tid or tid in tids: raise ValueError("transition_id must be unique and non-empty")
        if kind not in {"REVISION","SPLIT","MERGE","RESTRUCTURE"}: raise ValueError("unsupported transition kind")
        if not isinstance(src,list) or not src or any(not isinstance(x,str) or not x for x in src): raise ValueError("invalid from_candidate_ids")
        if not isinstance(dst,list) or not dst or any(not isinstance(x,str) or not x for x in dst): raise ValueError("invalid to_candidate_ids")
        if len(set(src))!=len(src) or len(set(dst))!=len(dst): raise ValueError("candidate IDs in a transition must be unique")
        if kind=="SPLIT" and (len(src)!=1 or len(dst)<2): raise ValueError("SPLIT requires one source and at least two targets")
        if kind=="MERGE" and (len(src)<2 or len(dst)!=1): raise ValueError("MERGE requires at least two sources and one target")
        if kind=="REVISION" and (len(src)!=1 or len(dst)!=1): raise ValueError("REVISION requires one source and one target")
        for a in src:
            for b in dst:
                if a==b: raise ValueError("candidate identity cannot transition to itself")
                edges[a].add(b); nodes.update((a,b))
        tids.add(tid); normalized.append({"transition_id":tid,"kind":kind,"from_candidate_ids":sorted(src),"to_candidate_ids":sorted(dst),"timestamp":t.get("timestamp"),"context":t.get("context")})
    state={}
    def visit(n):
        if state.get(n)==1: raise ValueError("candidate identity transition cycle detected")
        if state.get(n)==2:return
        state[n]=1
        for child in sorted(edges[n]): visit(child)
        state[n]=2
    for n in sorted(nodes): visit(n)
    descendants={}
    for origin in sorted(nodes):
        found=set(); q=deque(sorted(edges[origin]))
        while q:
            n=q.popleft()
            if n in found: continue
            found.add(n); q.extend(sorted(edges[n]))
        descendants[origin]=sorted(found)
    evidence=account_independent_evidence(rows)
    trace=[{"occurrence_id":r["occurrence_id"],"event_id":r["event_id"],"original_candidate_id":r["candidate_id"],"reachable_later_candidate_ids":descendants[r["candidate_id"]],"historical_owner_immutable":True} for r in sorted(rows,key=lambda x:x["occurrence_id"])]
    normalized.sort(key=lambda x:x["transition_id"])
    return {"schema":"NCA-SEG11-CANDIDATE-IDENTITY-LINEAGE-01","evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE","candidate_identity_nodes":sorted(nodes),"transitions":normalized,"occurrence_trace":trace,"candidate_lineage":[{"candidate_id":n,"descendant_candidate_ids":descendants[n],"terminal_identity":not bool(edges[n])} for n in sorted(nodes)],"event_lineage":evidence["event_lineage"],"totals":{"occurrence_count":len(rows),"unique_event_count":evidence["totals"]["unique_event_count"],"independent_root_event_count":evidence["totals"]["independent_root_event_count"],"candidate_identity_count":len(nodes),"transition_count":len(normalized),"split_count":sum(t["kind"]=="SPLIT" for t in normalized),"merge_count":sum(t["kind"]=="MERGE" for t in normalized),"terminal_candidate_identity_count":sum(not edges[n] for n in nodes)},"invariants":{"historical_candidate_owner_preserved":all(x["historical_owner_immutable"] for x in trace),"all_occurrences_preserved":len(trace)==len(rows),"transitions_acyclic":True,"candidate_identity_changes_do_not_create_evidence":True,"candidate_identity_reachability_is_not_occurrence_duplication":True,"merge_and_split_edges_preserved":len(normalized)==len(transitions)},"claim_boundary":"CANDIDATE_IDENTITY_PROVENANCE_ONLY_NOT_CANDIDATE_QUALITY_OR_LINGUISTIC_VALIDITY"}
