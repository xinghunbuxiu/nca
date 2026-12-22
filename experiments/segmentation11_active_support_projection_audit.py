"""Independent recomputation of the active accepted-support projection."""
def audit_active_support_projection(lifecycle_result):
    if not isinstance(lifecycle_result, dict):
        raise ValueError("lifecycle_result must be an object")
    occurrences=lifecycle_result.get("occurrences")
    links=lifecycle_result.get("links")
    actual=lifecycle_result.get("active_accepted_support")
    if not isinstance(occurrences,list) or not isinstance(links,list) or not isinstance(actual,dict):
        raise ValueError("lifecycle result is missing occurrences, links, or active projection")
    occurrence_ids=[x.get("occurrence_id") for x in occurrences if isinstance(x,dict)]
    if len(occurrence_ids)!=len(occurrences) or any(not isinstance(x,str) or not x for x in occurrence_ids):
        raise ValueError("invalid occurrence records")
    if len(occurrence_ids)!=len(set(occurrence_ids)):
        raise ValueError("duplicate occurrence identity")
    known=set(occurrence_ids); link_ids=set(); pairs=set(); expected={}
    accepted_ids=[]; inactive_ids=[]
    for link in links:
        if not isinstance(link,dict):
            raise ValueError("invalid support link row")
        lid=link.get("link_id"); candidate=link.get("candidate_id"); oid=link.get("occurrence_id")
        state=link.get("lifecycle_state")
        if any(not isinstance(v,str) or not v for v in (lid,candidate,oid,state)):
            raise ValueError("support link lacks identity or lifecycle state")
        if lid in link_ids:
            raise ValueError("duplicate support link identity")
        link_ids.add(lid)
        if oid not in known:
            raise ValueError("support link references unknown occurrence")
        pair=(candidate,oid)
        if pair in pairs:
            raise ValueError("duplicate candidate-occurrence support pair")
        pairs.add(pair)
        if state=="ACCEPTED":
            expected.setdefault(candidate,set()).add(oid); accepted_ids.append(lid)
        else:
            inactive_ids.append(lid)
    normalized={k:sorted(v) for k,v in sorted(expected.items())}
    if any(not isinstance(k,str) or not k or not isinstance(v,list) or
           any(not isinstance(x,str) or not x for x in v) or len(v)!=len(set(v))
           for k,v in actual.items()):
        raise ValueError("invalid active support projection")
    normalized_actual={k:sorted(v) for k,v in sorted(actual.items())}
    return {
        "schema":"NCA-SEG11-ACTIVE-SUPPORT-PROJECTION-AUDIT-01",
        "expected_active_accepted_support":normalized,
        "observed_active_accepted_support":normalized_actual,
        "accepted_link_ids":sorted(accepted_ids),
        "inactive_link_ids":sorted(inactive_ids),
        "totals":{"occurrence_count":len(occurrences),"link_count":len(links),
                  "accepted_link_count":len(accepted_ids),"inactive_link_count":len(inactive_ids)},
        "invariants":{
            "projection_matches_recomputed_accepted_links":normalized==normalized_actual,
            "all_active_occurrences_exist":all(oid in known for values in normalized_actual.values() for oid in values),
            "no_nonaccepted_link_is_active":all(
                oid not in normalized_actual.get(link["candidate_id"],[])
                for link in links if link["lifecycle_state"]!="ACCEPTED"
                for oid in [link["occurrence_id"]]),
            "accepted_links_are_fully_projected":normalized==normalized_actual
        },
        "claim_boundary":"PROJECTION_CONSISTENCY_AUDIT_ONLY_NOT_LINGUISTIC_VALIDITY"
    }
