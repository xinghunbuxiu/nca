"""Audit support-link derivation against exact candidate lineage transitions."""
def audit_lineage_scoped_support(lineage_result, lifecycle_result):
    if not isinstance(lineage_result, dict) or not isinstance(lifecycle_result, dict):
        raise ValueError("lineage and lifecycle results must be objects")
    candidates=lineage_result.get("candidate_identity_nodes")
    transitions=lineage_result.get("transitions")
    links=lifecycle_result.get("links")
    occurrences=lifecycle_result.get("occurrences")
    if not all(isinstance(x,list) for x in (candidates,transitions,links,occurrences)):
        raise ValueError("missing candidate lineage or lifecycle collections")
    known_candidates=set(candidates)
    if len(known_candidates)!=len(candidates) or any(not isinstance(x,str) or not x for x in candidates):
        raise ValueError("duplicate or invalid candidate identity")
    known_occurrences={x.get("occurrence_id") for x in occurrences if isinstance(x,dict)}
    if len(known_occurrences)!=len(occurrences) or None in known_occurrences:
        raise ValueError("invalid occurrence inventory")
    normalized_transitions=[]
    descendants={x:set() for x in known_candidates}
    transition_ids=set()
    for t in transitions:
        if not isinstance(t,dict):
            raise ValueError("invalid lineage transition")
        tid=t.get("transition_id")
        kind=t.get("kind")
        src=t.get("from_candidate_ids"); dst=t.get("to_candidate_ids")
        if not isinstance(tid,str) or not tid or tid in transition_ids:
            raise ValueError("duplicate or invalid transition_id")
        transition_ids.add(tid)
        if kind not in {"REVISION","SPLIT","MERGE","RESTRUCTURE"}:
            raise ValueError("unsupported lineage transition kind")
        if not isinstance(src,list) or not isinstance(dst,list) or not src or not dst:
            raise ValueError("invalid transition candidate sets")
        if any(not isinstance(x,str) or not x for x in src+dst):
            raise ValueError("invalid transition candidate identity")
        if len(set(src))!=len(src) or len(set(dst))!=len(dst):
            raise ValueError("duplicate transition candidate")
        for a in src:
            for b in dst:
                if a not in known_candidates or b not in known_candidates:
                    raise ValueError("transition references unknown candidate")
                if a==b:
                    raise ValueError("self transition")
                descendants[a].add(b)
        normalized_transitions.append({"transition_id":tid,"kind":kind,
            "from":frozenset(src),"to":frozenset(dst)})
    # Reject cycles before computing transitive descendants; a cyclic graph must
    # never silently turn every reachable candidate into a descendant.
    visiting=set(); visited=set()
    def visit(node):
        if node in visiting:
            raise ValueError("candidate identity lineage cycle")
        if node in visited:
            return
        visiting.add(node)
        for child in descendants[node]:
            visit(child)
        visiting.remove(node); visited.add(node)
    for candidate in known_candidates:
        visit(candidate)
    for origin in known_candidates:
        pending=list(descendants[origin])
        while pending:
            node=pending.pop()
            for child in descendants[node]:
                if child not in descendants[origin]:
                    descendants[origin].add(child); pending.append(child)
    by_id={}
    for row in links:
        if not isinstance(row,dict):
            raise ValueError("invalid lifecycle link")
        lid=row.get("link_id")
        if not isinstance(lid,str) or not lid or lid in by_id:
            raise ValueError("duplicate or invalid link_id")
        if row.get("candidate_id") not in known_candidates:
            raise ValueError("link references unknown candidate")
        if row.get("occurrence_id") not in known_occurrences:
            raise ValueError("link references unknown occurrence")
        by_id[lid]=row
    child_parents={}; derivation_edges={}
    for lid,row in by_id.items():
        legacy=row.get("derived_from_link_id"); many=row.get("derived_from_link_ids")
        if many is not None:
            if not isinstance(many,list) or not many or any(not isinstance(x,str) or not x for x in many):
                raise ValueError("derived_from_link_ids must be a non-empty list of link IDs")
            if len(set(many))!=len(many):
                raise ValueError("duplicate parent link ID")
            if legacy is not None and (len(many)!=1 or legacy!=many[0]):
                raise ValueError("derived_from_link_id conflicts with derived_from_link_ids")
            parents=list(many)
        elif legacy is not None:
            if not isinstance(legacy,str) or not legacy:
                raise ValueError("invalid derived_from_link_id")
            parents=[legacy]
        else:
            continue
        if lid in parents:
            raise ValueError("support link cannot derive from itself")
        if any(p not in by_id for p in parents):
            raise ValueError("derived support link references unknown parent link")
        parent_candidates=[by_id[p]["candidate_id"] for p in parents]
        child_candidate=row["candidate_id"]
        if len(parents)==1:
            if child_candidate not in descendants[parent_candidates[0]]:
                raise ValueError("derived support link candidate is not a descendant of parent candidate")
        else:
            parent_set=set(parent_candidates)
            if len(parent_set)!=len(parent_candidates):
                raise ValueError("multi-parent links must reference distinct parent candidates")
            matches=[t for t in normalized_transitions
                     if t["kind"] in {"MERGE","RESTRUCTURE"}
                     and t["from"]==parent_set and child_candidate in t["to"]]
            if len(matches)!=1:
                raise ValueError("multi-parent support derivation must match exactly one MERGE or RESTRUCTURE transition")
        child_parents[lid]=sorted(parents)
        derivation_edges[lid]=set(parents)
    for lid in derivation_edges:
        pending=list(derivation_edges[lid]); seen=set()
        while pending:
            node=pending.pop()
            if node==lid:
                raise ValueError("support-link derivation cycle")
            if node in seen:
                continue
            seen.add(node); pending.extend(derivation_edges.get(node,()))
    active=[]; independently_accepted=[]; inherited_without_review=[]
    for lid,row in by_id.items():
        state=row.get("lifecycle_state"); history=row.get("lifecycle_history")
        if not isinstance(history,list):
            raise ValueError("missing lifecycle history")
        own_acceptance=any(isinstance(e,dict) and e.get("to_state")=="ACCEPTED" and
                           e.get("from_state")=="PROPOSED" for e in history)
        if state=="ACCEPTED":
            active.append(lid)
            if own_acceptance:
                independently_accepted.append(lid)
            else:
                inherited_without_review.append(lid)
    return {
        "schema":"NCA-SEG11-LINEAGE-SCOPED-SUPPORT-AUDIT-03",
        "candidate_descendants":{k:sorted(v) for k,v in sorted(descendants.items())},
        "derived_link_parent_map":dict(sorted(child_parents.items())),
        "active_link_ids":sorted(active),
        "independently_accepted_link_ids":sorted(independently_accepted),
        "invariants":{
            "all_derived_links_follow_candidate_lineage":True,
            "all_derived_links_have_existing_parents":all(all(p in by_id for p in ps) for ps in child_parents.values()),
            "multi_parent_derivations_match_exactly_one_transition":True,
            "candidate_identity_lineage_is_acyclic":True,
            "no_accepted_link_without_own_explicit_acceptance":not inherited_without_review,
            "all_active_links_are_independently_accepted":set(active)==set(independently_accepted),
            "occurrence_inventory_preserved":len(known_occurrences)==len(occurrences)
        },
        "violations":{"accepted_without_own_explicit_acceptance":sorted(inherited_without_review)},
        "claim_boundary":"LINEAGE_SCOPED_SUPPORT_AUDIT_ONLY_NOT_LINGUISTIC_VALIDITY"
    }
