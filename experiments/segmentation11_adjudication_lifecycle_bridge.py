"""Bridge revision-chained reviewer resolutions into the support-link lifecycle."""
from datetime import datetime, timezone
from experiments.segmentation11_revision_chained_adjudication import audit_revision_chained_adjudication
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_active_support_projection_audit import audit_active_support_projection

def _utc(value):
    parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None: raise ValueError("timezone-aware timestamp required")
    return parsed.astimezone(timezone.utc)

def audit_adjudication_lifecycle_bridge(occurrences, support_links, submissions, resolutions):
    """Resolve review rounds, then apply only legal explicit transitions to support links."""
    definitions=[]
    initial=[]
    link_ids=set()
    for raw in support_links:
        x=dict(raw); lid=x.get("link_id")
        if not isinstance(lid,str) or not lid or lid in link_ids: raise ValueError("unique link_id required")
        link_ids.add(lid)
        state=x.pop("lifecycle_state","PROPOSED")
        revision=x.pop("revision",0)
        definitions.append(x)
        initial.append({"link_id":lid,"state":state,"revision":revision})
    adjudication=audit_revision_chained_adjudication(initial,submissions,resolutions)
    resolutions_by_link={}
    for r in adjudication["resolutions"]:
        resolutions_by_link.setdefault(next(c["link_id"] for c in adjudication["conflicts"] if c["conflict_id"]==r["conflict_id"]),[]).append(r)
    resolution_by_link_revision={}
    for r in adjudication["resolutions"]:
        conflict=next(c for c in adjudication["conflicts"] if c["conflict_id"]==r["conflict_id"])
        resolution_by_link_revision[(conflict["link_id"],r["expected_revision"])]=r
    initial_revision={x["link_id"]:x["revision"] for x in initial}
    for s in adjudication["submissions"]:
        base_rev=initial_revision[s["link_id"]]
        if s["expected_revision"]>base_rev:
            prior=resolution_by_link_revision.get((s["link_id"],s["expected_revision"]-1))
            if prior is None or _utc(s["submitted_at"])<=_utc(prior["resolved_at"]):
                raise ValueError("new-revision submission must follow prior explicit resolution")
    events=[]
    for lid, rows in sorted(resolutions_by_link.items()):
        rows.sort(key=lambda r:r["expected_revision"])
        state=next(x["state"] for x in initial if x["link_id"]==lid)
        revision=next(x["revision"] for x in initial if x["link_id"]==lid)
        previous_time=None
        for r in rows:
            stamp=_utc(r["resolved_at"])
            if r["expected_revision"]!=revision: raise ValueError("resolution revision chain is not contiguous")
            if previous_time is not None and stamp<=previous_time: raise ValueError("resolution timestamps must increase by revision")
            events.append({
                "lifecycle_event_id":"lifecycle:"+r["resolution_id"],
                "decision_id":"decision:"+r["resolution_id"],
                "link_id":lid,"from_state":state,"to_state":r["selected_state"],
                "expected_revision":revision,"reviewer_id":r["adjudicator_id"],
                "occurred_at":stamp.isoformat().replace("+00:00","Z"),
                "rationale":r["rationale"],"evidence_refs":r["evidence_refs"]
            })
            state=r["selected_state"]; revision+=1; previous_time=stamp
    lifecycle=audit_candidate_support_link_lifecycle(occurrences,definitions,events)
    support_projection=audit_active_support_projection(lifecycle)
    if not all(support_projection["invariants"].values()):
        raise ValueError("active support projection failed independent recomputation")
    for lid, effective in adjudication["effective_links"].items():
        row=next(x for x in lifecycle["links"] if x["link_id"]==lid)
        if row["lifecycle_state"]!=effective["state"] or row["revision"]!=effective["revision"]:
            raise ValueError("lifecycle and adjudication effective states diverged")
    return {
        "schema":"NCA-SEG11-ADJUDICATION-LIFECYCLE-BRIDGE-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "adjudication":adjudication,"lifecycle_events":events,"lifecycle":lifecycle,\n        "support_projection_audit":support_projection,
        "invariants":{
            "effective_state_views_match":all(
                next(x for x in lifecycle["links"] if x["link_id"]==lid)["lifecycle_state"]==v["state"] and
                next(x for x in lifecycle["links"] if x["link_id"]==lid)["revision"]==v["revision"]
                for lid,v in adjudication["effective_links"].items()),
            "only_explicit_resolutions_become_lifecycle_events":len(events)==len(adjudication["resolutions"]),\n            "active_support_projection_matches_recomputed_links":support_projection["invariants"]["projection_matches_recomputed_accepted_links"],
            "unresolved_conflicts_do_not_mutate_lifecycle":all(
                next(x for x in lifecycle["links"] if x["link_id"]==c["link_id"])["revision"]==
                next(x["revision"] for x in initial if x["link_id"]==c["link_id"])
                for c in adjudication["conflicts"] if c["status"]=="UNRESOLVED")
        },
        "claim_boundary":"AUDIT_STATE_INTEGRATION_ONLY_NOT_LINGUISTIC_VALIDITY"
    }
