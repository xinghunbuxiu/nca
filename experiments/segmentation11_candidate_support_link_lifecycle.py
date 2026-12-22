"""Append-only lifecycle audit for candidate-occurrence support associations."""
STATES={"PROPOSED","ACCEPTED","REJECTED","RETRACTED","SUPERSEDED"}
ALLOWED={"PROPOSED":{"ACCEPTED","REJECTED","RETRACTED"},"ACCEPTED":{"RETRACTED","SUPERSEDED"},"REJECTED":{"PROPOSED"},"RETRACTED":{"PROPOSED"},"SUPERSEDED":set()}
def audit_candidate_support_link_lifecycle(occurrences,links,lifecycle_events=()):
 occurrences=[dict(x) for x in occurrences]; oids=[x["occurrence_id"] for x in occurrences]
 if len(oids)!=len(set(oids)): raise ValueError("duplicate occurrence_id")
 byid={}; pairs=set()
 for raw in links:
  x=dict(raw); req={"link_id","candidate_id","occurrence_id","relation_type"}
  if req-x.keys() or any(not isinstance(x.get(k),str) or not x[k] for k in req): raise ValueError("invalid support link")
  if x["link_id"] in byid or x["occurrence_id"] not in set(oids): raise ValueError("duplicate link or unknown occurrence")
  pair=(x["candidate_id"],x["occurrence_id"])
  if pair in pairs: raise ValueError("duplicate candidate-occurrence pair")
  pairs.add(pair); byid[x["link_id"]]=x
 state={k:"PROPOSED" for k in byid}; hist={k:[] for k in byid}; eventids=set()
 for raw in lifecycle_events:
  e=dict(raw); req={"lifecycle_event_id","link_id","from_state","to_state"}
  if req-e.keys() or any(not isinstance(e.get(k),str) or not e[k] for k in req): raise ValueError("invalid lifecycle event")
  if e["lifecycle_event_id"] in eventids: raise ValueError("duplicate lifecycle event")
  eventids.add(e["lifecycle_event_id"]); lid=e["link_id"]
  if lid not in byid: raise ValueError("unknown link")
  a,b=e["from_state"],e["to_state"]
  if a not in STATES or b not in STATES or state[lid]!=a or b not in ALLOWED[a]: raise ValueError("stale or illegal transition")
  state[lid]=b; hist[lid].append(e)
 for x in byid.values():
  p=x.get("derived_from_link_id")
  if p is not None and p not in byid: raise ValueError("unknown parent link")
  if p==x["link_id"]: raise ValueError("self-derived link")
 active={}
 for lid,x in byid.items():
  if state[lid]=="ACCEPTED": active.setdefault(x["candidate_id"],set()).add(x["occurrence_id"])
 active={k:sorted(v) for k,v in sorted(active.items())}
 rows=[{**byid[k],"lifecycle_state":state[k],"lifecycle_history":hist[k]} for k in sorted(byid)]
 counts={s.lower()+"_link_count":sum(v==s for v in state.values()) for s in STATES}
 return {"schema":"NCA-SEG11-CANDIDATE-SUPPORT-LINK-LIFECYCLE-01","evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE","occurrences":occurrences,"links":rows,"active_accepted_support":active,"totals":{"occurrence_count":len(occurrences),"support_link_count":len(rows),**counts},"invariants":{"occurrences_preserved":len(occurrences)==len(oids),"retraction_preserves_occurrence_records":len(occurrences)==len(oids),"explicit_links_required_for_inheritance":all(x.get("derived_from_link_id") is None or x["derived_from_link_id"] in byid for x in byid.values())},"policy":{"initial_state":"PROPOSED","only_ACCEPTED_counts":True,"automatic_split_merge_inheritance":False,"parent_state_inherited":False,"retraction_deletes_occurrence":False},"claim_boundary":"ASSOCIATION_LIFECYCLE_ONLY_NOT_LINGUISTIC_VALIDITY"}
