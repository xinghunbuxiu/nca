"""Revision-chained, append-only multi-reviewer adjudication ledger (SEG-11)."""
from collections import defaultdict
from datetime import datetime, timezone
import hashlib, json

PROPOSABLE={"ACCEPTED","REJECTED","RETRACTED","SUPERSEDED"}
def _utc(value):
    if not isinstance(value,str) or not value: raise ValueError("timestamp required")
    try: parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError as exc: raise ValueError("timestamp must be valid ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None: raise ValueError("timestamp must include timezone")
    return parsed.astimezone(timezone.utc)
def _conflict_id(link_id,revision,submission_ids):
    raw=json.dumps([link_id,revision,sorted(submission_ids)],separators=(",",":"),ensure_ascii=False)
    return "conflict-"+hashlib.sha256(raw.encode()).hexdigest()[:20]

def audit_revision_chained_adjudication(initial_links,submissions,resolutions=()):
    links={}
    for x0 in initial_links:
        x=dict(x0); lid,state,rev=x.get("link_id"),x.get("state"),x.get("revision")
        if not isinstance(lid,str) or not lid or not isinstance(state,str) or not state: raise ValueError("initial link requires link_id and state")
        if lid in links or not isinstance(rev,int) or isinstance(rev,bool) or rev<0: raise ValueError("duplicate link or invalid revision")
        links[lid]={"state":state,"revision":rev}
    rows=[]; ids=set(); reviewer_keys=set(); groups=defaultdict(list)
    for x0 in submissions:
        s=dict(x0); req=("submission_id","link_id","expected_revision","reviewer_id","submitted_at","proposed_state","rationale","evidence_refs")
        if any(k not in s for k in req): raise ValueError("submission missing required audit field")
        for k in ("submission_id","link_id","reviewer_id","submitted_at","proposed_state","rationale"):
            if not isinstance(s[k],str) or not s[k]: raise ValueError("submission audit fields must be non-empty strings")
        rev=s["expected_revision"]
        if not isinstance(rev,int) or isinstance(rev,bool) or rev<0: raise ValueError("invalid expected_revision")
        if s["proposed_state"] not in PROPOSABLE: raise ValueError("invalid proposed_state")
        if not isinstance(s["evidence_refs"],list) or any(not isinstance(v,str) or not v for v in s["evidence_refs"]): raise ValueError("evidence_refs must contain non-empty strings")
        if s["submission_id"] in ids or s["link_id"] not in links: raise ValueError("duplicate submission_id or unknown link")
        key=(s["link_id"],rev,s["reviewer_id"])
        if key in reviewer_keys: raise ValueError("reviewer may submit only once per link revision")
        reviewer_keys.add(key); ids.add(s["submission_id"]); s["_utc"]=_utc(s["submitted_at"]); s["status"]="PENDING_REPLAY"
        groups[(s["link_id"],rev)].append(s); rows.append(s)
    resolutions0=[]; resolution_ids=set(); by_conflict={}
    for x0 in resolutions:
        r=dict(x0); req=("resolution_id","conflict_id","adjudicator_id","resolved_at","expected_revision","selected_state","rationale","evidence_refs","submission_ids")
        if any(k not in r for k in req): raise ValueError("resolution missing required audit field")
        for k in ("resolution_id","conflict_id","adjudicator_id","resolved_at","selected_state","rationale"):
            if not isinstance(r[k],str) or not r[k]: raise ValueError("resolution audit fields must be non-empty strings")
        rev=r["expected_revision"]
        if not isinstance(rev,int) or isinstance(rev,bool) or rev<0: raise ValueError("invalid resolution revision")
        if not isinstance(r["submission_ids"],list) or any(not isinstance(v,str) or not v for v in r["submission_ids"]): raise ValueError("resolution submission_ids invalid")
        if not isinstance(r["evidence_refs"],list) or any(not isinstance(v,str) or not v for v in r["evidence_refs"]): raise ValueError("resolution evidence_refs invalid")
        if r["resolution_id"] in resolution_ids or r["conflict_id"] in by_conflict: raise ValueError("duplicate resolution")
        resolution_ids.add(r["resolution_id"]); r["_utc"]=_utc(r["resolved_at"]); by_conflict[r["conflict_id"]]=r; resolutions0.append(r)
    effective={k:dict(v) for k,v in links.items()}; conflicts=[]
    for lid in sorted(links):
        current=dict(links[lid])
        max_rev=max((rev for (l,rev) in groups if l==lid),default=current["revision"])
        for rev in range(current["revision"],max_rev+1):
            group=groups.get((lid,rev),[])
            if rev>current["revision"]: raise ValueError("future revision submission without a resolved predecessor")
            if not group: continue
            matching=[]
            for r in resolutions0:
                if r["expected_revision"]!=rev: continue
                eligible=[s for s in group if s["_utc"]<r["_utc"]]
                if len({s["proposed_state"] for s in eligible})>1:
                    cid=_conflict_id(lid,rev,[s["submission_id"] for s in eligible])
                    if cid==r["conflict_id"]: matching.append((r,eligible))
            if len(matching)>1: raise ValueError("multiple resolutions target same link revision")
            if matching:
                r,eligible=matching[0]; eids=sorted(s["submission_id"] for s in eligible)
                if sorted(r["submission_ids"])!=eids: raise ValueError("resolution must reference every pre-resolution submission exactly")
                states=sorted({s["proposed_state"] for s in eligible})
                if r["selected_state"] not in states: raise ValueError("resolution selected_state was not submitted")
                if r["_utc"]<=max(s["_utc"] for s in eligible): raise ValueError("resolution must follow all conflict submissions")
                conflicts.append({"conflict_id":r["conflict_id"],"link_id":lid,"expected_revision":rev,"submission_ids":eids,"proposed_states":states,"status":"RESOLVED","resolution_id":r["resolution_id"]})
                eligible_ids=set(eids)
                for s in group: s["status"]="CONFLICTING_SUBMISSION" if s["submission_id"] in eligible_ids else "STALE_REVISION"
                current={"state":r["selected_state"],"revision":current["revision"]+1}
            elif len({s["proposed_state"] for s in group})>1:
                cid=_conflict_id(lid,rev,[s["submission_id"] for s in group])
                conflicts.append({"conflict_id":cid,"link_id":lid,"expected_revision":rev,"submission_ids":sorted(s["submission_id"] for s in group),"proposed_states":sorted({s["proposed_state"] for s in group}),"status":"UNRESOLVED"})
                for s in group: s["status"]="CONFLICTING_SUBMISSION"
                if any(r["expected_revision"]==rev for r in resolutions0): raise ValueError("resolution references incomplete or unknown conflict")
                break
            else:
                for s in group: s["status"]="NON_CONFLICTING_SUBMISSION"
        effective[lid]=current
    known={c["conflict_id"] for c in conflicts}
    if any(r["conflict_id"] not in known for r in resolutions0): raise ValueError("resolution references unknown, stale, or incomplete conflict")
    for s in rows:
        if s["status"]=="PENDING_REPLAY":
            if s["expected_revision"]<effective[s["link_id"]]["revision"]: s["status"]="STALE_REVISION"
            elif s["expected_revision"]>effective[s["link_id"]]["revision"]: raise ValueError("future revision submission without a resolved predecessor")
            else: s["status"]="NON_CONFLICTING_SUBMISSION"
    rows.sort(key=lambda s:(s["link_id"],s["expected_revision"],s["_utc"],s["reviewer_id"],s["submission_id"]))
    for s in rows: s.pop("_utc")
    resolutions0.sort(key=lambda r:(r["_utc"],r["resolution_id"]))
    for r in resolutions0: r.pop("_utc")
    conflicts.sort(key=lambda c:(c["link_id"],c["expected_revision"],c["conflict_id"]))
    return {"schema":"NCA-SEG11-REVISION-CHAINED-ADJUDICATION-02","evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
      "submissions":rows,"conflicts":conflicts,"resolutions":resolutions0,"effective_links":{k:effective[k] for k in sorted(effective)},
      "totals":{"submission_count":len(rows),"stale_submission_count":sum(s["status"]=="STALE_REVISION" for s in rows),"conflict_count":len(conflicts),"unresolved_conflict_count":sum(c["status"]=="UNRESOLVED" for c in conflicts),"resolved_conflict_count":sum(c["status"]=="RESOLVED" for c in conflicts)},
      "invariants":{"all_submissions_preserved":len(rows)==len(ids),
        "stale_submissions_do_not_change_effective_revision":all(s["status"]!="STALE_REVISION" or s["expected_revision"]<effective[s["link_id"]]["revision"] for s in rows),
        "every_resolved_conflict_has_complete_submission_set":all(c["status"]!="RESOLVED" or sorted(next(r["submission_ids"] for r in resolutions0 if r["resolution_id"]==c["resolution_id"]))==c["submission_ids"] for c in conflicts),
        "revision_advances_only_through_explicit_resolution":all(effective[l]["revision"]==links[l]["revision"]+sum(c["link_id"]==l and c["status"]=="RESOLVED" for c in conflicts) for l in links)},
      "policy":{"append_only_submissions":True,"stale_revision_fail_closed":True,"last_write_wins":False,"majority_rule":False,"explicit_resolution_required":True},
      "claim_boundary":"REVISION_CHAIN_AND_STALE_SUBMISSION_CONTROL_ONLY_NOT_LINGUISTIC_VALIDITY"}

# CI replay marker: revision-chain test suite is part of this workflow.
