"""Evidence-grounded conflict diagnosis; plans are proposals, never results."""
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from typing import Any, Callable
from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_records import seal_record, calculate_verification_plan_digest

class ConflictDiagnosisError(ValueError): pass
_KEYS={"experiment_type","hypotheses","independent_variables","dependent_variables","controlled_variables","protocol","decision_rule","safety_constraints"}
_TYPES={"OBSERVATIONAL","INTERVENTIONAL","COMPUTATIONAL","SIMULATION"}

def _ref(r):
 return {"record_id":r["record_id"],"record_type":r["record_type"],"digest":r["content_digest"]}
def _arr(v,name,minimum,maximum=30):
 if not isinstance(v,list) or not minimum<=len(v)<=maximum or any(not isinstance(x,str) or not x.strip() or len(x)>2000 for x in v) or len(v)!=len(set(v)):
  raise ConflictDiagnosisError(f"{name} must be a unique array of {minimum}..{maximum} non-empty strings")
 return v
def _plan(raw):
 if not isinstance(raw,dict) or set(raw)!=_KEYS: raise ConflictDiagnosisError("invalid verification plan shape")
 if raw["experiment_type"] not in _TYPES: raise ConflictDiagnosisError("unsupported experiment_type")
 hs=raw["hypotheses"]
 if not isinstance(hs,list) or not 2<=len(hs)<=12: raise ConflictDiagnosisError("at least two competing hypotheses are required")
 ids=set(); predictions=set(); out=[]
 for h in hs:
  if not isinstance(h,dict) or set(h)!={"hypothesis_id","proposition","expected_observation"}: raise ConflictDiagnosisError("invalid hypothesis shape")
  for k,n in (("hypothesis_id",100),("proposition",2000),("expected_observation",2000)):
   if not isinstance(h[k],str) or not h[k].strip() or len(h[k])>n: raise ConflictDiagnosisError(f"invalid hypothesis {k}")
  if h["hypothesis_id"] in ids: raise ConflictDiagnosisError("duplicate hypothesis_id")
  ids.add(h["hypothesis_id"]); predictions.add(h["expected_observation"].strip().casefold()); out.append(dict(h))
 if len(predictions)<2: raise ConflictDiagnosisError("hypotheses must predict distinguishable observations")
 result={"plan_version":"1.0","experiment_type":raw["experiment_type"],"hypotheses":out,
 "independent_variables":_arr(raw["independent_variables"],"independent_variables",1),
 "dependent_variables":_arr(raw["dependent_variables"],"dependent_variables",1),
 "controlled_variables":_arr(raw["controlled_variables"],"controlled_variables",0),
 "protocol":_arr(raw["protocol"],"protocol",2),
 "decision_rule":raw["decision_rule"],"safety_constraints":_arr(raw["safety_constraints"],"safety_constraints",0)}
 if not isinstance(result["decision_rule"],str) or not result["decision_rule"].strip() or len(result["decision_rule"])>3000: raise ConflictDiagnosisError("invalid decision_rule")
 result["plan_digest"]=calculate_verification_plan_digest(result)
 return result

def diagnose_conflict(*,archive:KnowledgeArchive,records:list[dict],contradiction_relation_id:str,
 planner:Callable[[dict,dict,list[dict]],dict],planner_id:str,planner_version:str,created_at:str|None=None)->dict[str,Any]:
 if not isinstance(archive,KnowledgeArchive): raise TypeError("archive must be KnowledgeArchive")
 if not callable(planner): raise ConflictDiagnosisError("explicit verification planner required")
 for v,n,m in ((contradiction_relation_id,"contradiction_relation_id",200),(planner_id,"planner_id",200),(planner_version,"planner_version",100)):
  if not isinstance(v,str) or not v.strip() or len(v)>m: raise ConflictDiagnosisError(f"{n} must be bounded non-empty text")
 try: validate_record_set(records)
 except (TypeError,ValueError) as e: raise ConflictDiagnosisError(f"invalid closed record set: {e}") from e
 by={r["record_id"]:r for r in records}; rel=by.get(contradiction_relation_id)
 if rel is None or rel["record_type"]!="relation" or rel["payload"]["predicate"]!="CONTRADICTS": raise ConflictDiagnosisError("persisted CONTRADICTS relation required")
 if rel["lifecycle"]["state"]!="UNDER_REVIEW": raise ConflictDiagnosisError("relation must remain UNDER_REVIEW")
 old=by.get(rel["payload"]["subject"]["record_id"]); new=by.get(rel["payload"]["object"]["record_id"])
 if old is None or new is None or old["record_type"]!="claim" or new["record_type"]!="claim": raise ConflictDiagnosisError("relation endpoints must resolve to claims")
 evidence=[]
 for ref in rel["payload"].get("evidence_refs",[]):
  row=by.get(ref["record_id"])
  if row is None or row["record_type"]!="evidence": raise ConflictDiagnosisError("relation evidence must resolve")
  evidence.append(row)
 if not evidence: raise ConflictDiagnosisError("source evidence is required")
 plan=_plan(planner(dict(old),dict(new),[dict(x) for x in evidence]))
 ts=created_at or datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
 try: datetime.fromisoformat(ts.replace("Z","+00:00"))
 except (AttributeError,ValueError) as e: raise ConflictDiagnosisError("created_at must be ISO-8601") from e
 parents=[_ref(rel),_ref(old),_ref(new)]+[_ref(x) for x in evidence]
 key=rel["content_digest"]+":"+planner_id+":"+planner_version
 uncertainty=seal_record({"schema":"NCA-KNOWLEDGE-RECORD","schema_version":"1.0.0",
 "record_id":"conflict-verification:"+hashlib.sha256(key.encode()).hexdigest()[:32],
 "record_type":"uncertainty","created_at":ts,"origin_node":"nca:conflict-diagnosis",
 "producer":{"name":planner_id,"version":planner_version},
 "provenance":{"method":"evidence_grounded_conflict_diagnosis","method_version":"0.1","parents":parents},
 "access":{"classification":"INTERNAL"},"retention":{"class":"PERMANENT_RESEARCH"},
 "lifecycle":{"state":"UNDER_REVIEW","reason":"Plan proposal only; no experiment has run"},
 "content_digest":"sha256:"+"0"*64,
 "payload":{"target_ref":_ref(old),"uncertainty_kind":"CONFLICT","reason":"Competing claims require discriminating verification",
 "competing_interpretations":[old["payload"]["proposition"],new["payload"]["proposition"]],
 "resolution_criteria":["Run or acquire observations under stated controls","Compare observations with each prediction","Retain uncertainty if results do not discriminate"],"verification_plan":plan}})
 event=seal_record({"schema":"NCA-KNOWLEDGE-RECORD","schema_version":"1.0.0",
 "record_id":"conflict-diagnosis-event:"+hashlib.sha256(uncertainty["content_digest"].encode()).hexdigest()[:32],
 "record_type":"learning_event","created_at":ts,"origin_node":"nca:conflict-diagnosis",
 "producer":{"name":"nca.conflict_diagnosis","version":"0.1"},
 "provenance":{"method":"evidence_grounded_conflict_diagnosis","method_version":"0.1","parents":parents+[_ref(uncertainty)]},
 "access":{"classification":"INTERNAL"},"retention":{"class":"PERMANENT_RESEARCH"},
 "lifecycle":{"state":"UNDER_REVIEW","reason":"Verification plan proposed"},
 "content_digest":"sha256:"+"0"*64,
 "payload":{"event_type":"EVALUATE","input_digests":[rel["content_digest"],old["content_digest"],new["content_digest"]],
 "output_refs":[_ref(uncertainty)],"method":"evidence_grounded_conflict_diagnosis","method_version":"0.1",
 "model_version":planner_version,"evaluation_status":"PENDING"}})
 outputs=[uncertainty,event]
 try: validation=validate_record_set(records+outputs)
 except (TypeError,ValueError) as e: raise ConflictDiagnosisError(f"output validation failed: {e}") from e
 digests=[archive.put_record(x) for x in outputs]
 return {"uncertainty_id":uncertainty["record_id"],"verification_plan":plan,"record_ids":[x["record_id"] for x in outputs],
 "record_blob_digests":digests,"validation":validation,"experiment_executed":False,"claims_promoted":False,"truth_assessment_performed":False}
