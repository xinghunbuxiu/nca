"""Audit candidate support links against candidate identity lineage without inheritance."""
def audit_lineage_scoped_support(lineage_result, lifecycle_result):
    if not isinstance(lineage_result,dict) or not isinstance(lifecycle_result,dict):
        raise ValueError("lineage and lifecycle results must be objects")
    candidates=lineage_result.get("candidate_identity_nodes")
    transitions=lineage_result.get("transitions")
    links=lifecycle_result.get("links")
    occurrences=lifecycle_result.get("occurrences")
    if not all(isinstance(x,list) for x in (candidates,transitions,links,occurrences)):
        raise ValueError("missing candidate lineage or lifecycle collections")
    known_candidates=set(candidates)
    if len(known_candidates)!=len(candidates): raise ValueError("duplicate candidate identity")
    known_occurrences={x.get("occurrence_id") for x in occurrences if isinstance(x,dict)}
    if len(known_occurrences)!=len(occurrences) or None in known_occurrences:
        raise ValueError("invalid occurrence inventory")
    descendants={x:set() for x in known_candidates}
    for t in transitions:
        if not isinstance(t,dict): raise ValueError("invalid lineage transition")
        for src in t.get("from_candidate_ids",[]):
            for dst in t.get("to_candidate_ids",[]):
                if src not in known_candidates or dst not in known_candidates:
                    raise ValueError("transition references unknown candidate")
                if src==dst: raise ValueError("self transition")
                descendants[src].add(dst)
    # Transitive closure; identity lineage itself separately validates acyclicity.
    for origin in known_candidates:
        pending=list(descendants[origin])
        while pending:
            node=pending.pop()
            for child in descendants[node]:
                if child not in descendants[origin]:
                    descendants[origin].add(child); pending.append(child)
    by_id={}
    for row in links:
        if not isinstance(row,dict): raise ValueError("invalid lifecycle link")
        lid=row.get("link_id")
        if not isinstance(lid,str) or not lid or lid in by_id: raise ValueError("duplicate or invalid link_id")
        if row.get("candidate_id") not in known_candidates: raise ValueError("link references unknown candidate")
        if row.get("occurrence_id") not in known_occurrences: raise ValueError("link references unknown occurrence")
        by_id[lid]=row
    child_parent={}
    for lid,row in by_id.items():
        parent=row.get("derived_from_link_id")
        if parent is None: continue
        if parent not in by_id: raise ValueError("derived support link references unknown parent link")
        parent_candidate=by_id[parent]["candidate_id"]
        if row["candidate_id"] not in descendants[parent_candidate]:
            raise ValueError("derived support link candidate is not a descendant of parent candidate")
        if parent==lid: raise ValueError("support link cannot derive from itself")
        child_parent[lid]=parent
    for lid in child_parent:
        seen=set(); cur=lid
        while cur in child_parent:
            if cur in seen: raise ValueError("support-link derivation cycle")
            seen.add(cur); cur=child_parent[cur]
    active=[]; independently_accepted=[]; inherited_without_review=[]
    for lid,row in by_id.items():
        state=row.get("lifecycle_state")
        history=row.get("lifecycle_history")
        if not isinstance(history,list): raise ValueError("missing lifecycle history")
        own_acceptance=any(isinstance(e,dict) and e.get("to_state")=="ACCEPTED" and
                           e.get("from_state")=="PROPOSED" for e in history)
        if state=="ACCEPTED":
            active.append(lid)
            if own_acceptance: independently_accepted.append(lid)
            else: inherited_without_review.append(lid)
    return {
        "schema":"NCA-SEG11-LINEAGE-SCOPED-SUPPORT-AUDIT-01",
        "candidate_descendants":{k:sorted(v) for k,v in sorted(descendants.items())},
        "derived_link_parent_map":dict(sorted(child_parent.items())),
        "active_link_ids":sorted(active),
        "independently_accepted_link_ids":sorted(independently_accepted),
        "invariants":{
            "all_derived_links_follow_candidate_lineage":True,
            "all_derived_links_have_existing_parent":all(p in by_id for p in child_parent.values()),
            "no_accepted_link_without_own_explicit_acceptance":not inherited_without_review,
            "all_active_links_are_independently_accepted":set(active)==set(independently_accepted),
            "occurrence_inventory_preserved":len(known_occurrences)==len(occurrences)
        },
        "violations":{"accepted_without_own_explicit_acceptance":sorted(inherited_without_review)},
        "claim_boundary":"LINEAGE_SCOPED_SUPPORT_AUDIT_ONLY_NOT_LINGUISTIC_VALIDITY"
    }
