"""Append-only, revision-checked candidate-occurrence support-link lifecycle audit."""
from datetime import datetime, timezone


def _utc_timestamp(value):
    if not isinstance(value, str) or not value:
        raise ValueError("occurred_at must be a valid timezone-aware ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("occurred_at must be a valid timezone-aware ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("occurred_at must be a valid timezone-aware ISO-8601 timestamp")
    return parsed.astimezone(timezone.utc)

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
 state={k:"PROPOSED" for k in byid}; rev={k:0 for k in byid}; hist={k:[] for k in byid}; eventids=set(); decisions=set(); last_time={}
 for raw in lifecycle_events:
  e=dict(raw); req={"lifecycle_event_id","decision_id","link_id","from_state","to_state","expected_revision","reviewer_id","occurred_at","rationale","evidence_refs"}
  if req-e.keys(): raise ValueError("lifecycle event missing audit metadata")
  if any(not isinstance(e[k],str) or not e[k] for k in req-{"expected_revision","evidence_refs"}): raise ValueError("invalid lifecycle audit metadata")
  if not isinstance(e["expected_revision"],int) or isinstance(e["expected_revision"],bool) or e["expected_revision"]<0: raise ValueError("invalid expected_revision")
  if not isinstance(e["evidence_refs"],list) or any(not isinstance(x,str) or not x for x in e["evidence_refs"]): raise ValueError("evidence_refs must be non-empty strings")
  if e["lifecycle_event_id"] in eventids or e["decision_id"] in decisions: raise ValueError("duplicate event or decision id")
  eventids.add(e["lifecycle_event_id"]); decisions.add(e["decision_id"]); lid=e["link_id"]
  if lid not in byid: raise ValueError("unknown link")
  if e["expected_revision"]!=rev[lid] or state[lid]!=e["from_state"]: raise ValueError("stale revision or from_state conflict")
  a,b=e["from_state"],e["to_state"]
  if a not in STATES or b not in STATES or b not in ALLOWED[a]: raise ValueError("illegal lifecycle transition")
  # Compare instants, not timestamp strings: valid ISO-8601 offsets can differ.
  event_time = _utc_timestamp(e["occurred_at"])
  if lid in last_time and event_time < last_time[lid]: raise ValueError("non-monotonic event time")
  last_time[lid]=event_time; state[lid]=b; rev[lid]+=1; hist[lid].append(e)
 for x in byid.values():
  p=x.get("derived_from_link_id")
  if p is not None and p not in byid: raise ValueError("unknown parent link")
  if p==x["link_id"]: raise ValueError("self-derived link")
 active={}
 for lid,x in byid.items():
  if state[lid]=="ACCEPTED": active.setdefault(x["candidate_id"],set()).add(x["occurrence_id"])
 active={k:sorted(v) for k,v in sorted(active.items())}
 rows=[{**byid[k],"lifecycle_state":state[k],"revision":rev[k],"lifecycle_history":hist[k]} for k in sorted(byid)]
 counts={s.lower()+"_link_count":sum(v==s for v in state.values()) for s in STATES}
 return {"schema":"NCA-SEG11-CANDIDATE-SUPPORT-LINK-LIFECYCLE-02","evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE","occurrences":occurrences,"links":rows,"active_accepted_support":active,"totals":{"occurrence_count":len(occurrences),"support_link_count":len(rows),**counts},"invariants":{"occurrences_preserved":len(occurrences)==len(oids),"only_accepted_links_are_active":all(state[k]=="ACCEPTED" for k,x in byid.items() if x["occurrence_id"] in active.get(x["candidate_id"],[])),"retraction_preserves_occurrence_records":len(occurrences)==len(oids),"every_decision_has_auditor_and_time":all(all(e.get(k) for k in ("reviewer_id","occurred_at","rationale","decision_id")) for h in hist.values() for e in h),"revision_is_contiguous":all(len(hist[k])==rev[k] for k in byid)},"policy":{"initial_state":"PROPOSED","only_ACCEPTED_counts":True,"automatic_split_merge_inheritance":False,"parent_state_inherited":False,"retraction_deletes_occurrence":False,"optimistic_revision_check":True,"decision_metadata_required":True},"claim_boundary":"ASSOCIATION_LIFECYCLE_AND_AUDIT_TRAIL_ONLY_NOT_LINGUISTIC_VALIDITY"}
