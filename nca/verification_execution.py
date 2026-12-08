"""Explicit-adapter verification execution; never executes arbitrary commands.

v0.1 supports COMPUTATIONAL and SIMULATION plans only. The caller supplies a
trusted executor and evaluator adapter. This module is orchestration and
provenance capture, not a sandbox or a truth oracle.
"""
from __future__ import annotations
import copy, hashlib, json
from datetime import datetime, timezone
from typing import Any, Callable
from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_records import seal_record

class VerificationExecutionError(ValueError): pass

OUTCOMES={"SUPPORTS_HYPOTHESIS","REFUTES_HYPOTHESIS","INCONCLUSIVE"}
def _ref(row):
 return {"record_id":row["record_id"],"record_type":row["record_type"],"digest":row["content_digest"]}
def _digest(value):
 return "sha256:"+hashlib.sha256(value).hexdigest()
def _now():
 return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
def _record(rid,kind,ts,producer,method,payload,parents,state="UNDER_REVIEW",reason="Verification output; not a truth promotion"):
 return seal_record({"schema":"NCA-KNOWLEDGE-RECORD","schema_version":"1.0.0","record_id":rid,
  "record_type":kind,"created_at":ts,"origin_node":"nca:verification-execution",
  "producer":producer,"provenance":{"method":method,"method_version":"0.1","parents":parents},
  "access":{"classification":"INTERNAL"},"retention":{"class":"PERMANENT_RESEARCH"},
  "lifecycle":{"state":state,"reason":reason},"content_digest":"sha256:"+"0"*64,"payload":payload})

def execute_verification(*,archive:KnowledgeArchive,records:list[dict],plan_record_id:str,run_id:str,
 executor_id:str,executor_version:str,executor:Callable[[dict],dict],
 evaluator:Callable[[dict,list[dict]],dict],created_at:str|None=None)->dict[str,Any]:
 """Run one injected adapter and archive raw observations separately from conclusions."""
 if not isinstance(archive,KnowledgeArchive): raise TypeError("archive must be KnowledgeArchive")
 for value,name,limit in ((run_id,"run_id",200),(executor_id,"executor_id",200),(executor_version,"executor_version",100)):
  if not isinstance(value,str) or not value.strip() or len(value)>limit: raise VerificationExecutionError(f"{name} must be bounded non-empty text")
 if not callable(executor) or not callable(evaluator): raise VerificationExecutionError("explicit executor and evaluator adapters are required")
 try: validate_record_set(records)
 except (TypeError,ValueError) as exc: raise VerificationExecutionError(f"input record set invalid: {exc}") from exc
 by={r["record_id"]:r for r in records}; plan_record=by.get(plan_record_id)
 if plan_record is None or plan_record["record_type"]!="uncertainty": raise VerificationExecutionError("verification plan uncertainty record is required")
 plan=plan_record["payload"].get("verification_plan")
 if not plan: raise VerificationExecutionError("uncertainty record has no verification plan")
 if plan["experiment_type"] not in {"COMPUTATIONAL","SIMULATION"}:
  raise VerificationExecutionError("v0.1 executor only permits COMPUTATIONAL and SIMULATION; observational/interventional work requires a separate approval workflow")
 if plan["plan_digest"]!=__import__("nca.knowledge_records",fromlist=["calculate_verification_plan_digest"]).calculate_verification_plan_digest(plan):
  raise VerificationExecutionError("verification plan commitment is invalid")
 run_key=hashlib.sha256((plan["plan_digest"]+":"+run_id).encode()).hexdigest()[:32]
 event_id="verification-run:"+run_key
 if any(r["record_id"]==event_id for r in records): raise VerificationExecutionError("run_id already exists for this plan in the supplied record set")
 started=created_at or _now()
 try: datetime.fromisoformat(started.replace("Z","+00:00"))
 except (AttributeError,ValueError) as exc: raise VerificationExecutionError("created_at must be ISO-8601") from exc
 try:
  reservation_digest=archive.reserve_verification_run(plan["plan_digest"],run_id)
  archive.append_verification_run_event(plan["plan_digest"],run_id,"RUNNING",{"started_at":started})
 except (TypeError,ValueError) as exc: raise VerificationExecutionError(f"verification run reservation/lifecycle failed: {exc}") from exc
 outputs=[]; observations=[]; execution_error=None
 try:
  raw=executor(copy.deepcopy(plan))
  if not isinstance(raw,dict) or set(raw)!={"observations","environment","started_at","finished_at"}: raise VerificationExecutionError("executor returned an invalid envelope")
  env=raw["environment"]
  if not isinstance(env,dict): raise VerificationExecutionError("executor environment must be a JSON object")
  env_bytes=json.dumps(env,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
  env_digest=_digest(env_bytes)
  started=raw["started_at"]; finished=raw["finished_at"]
  for stamp in (started,finished): datetime.fromisoformat(stamp.replace("Z","+00:00"))
  if not isinstance(raw["observations"],list) or not raw["observations"]: raise VerificationExecutionError("successful execution must return at least one observation")
  seen=set()
  for i,item in enumerate(raw["observations"]):
   if not isinstance(item,dict) or set(item)!={"observation_id","raw_output","summary","observed_at"}: raise VerificationExecutionError("invalid observation envelope")
   oid=item["observation_id"]; blob=item["raw_output"]; summary=item["summary"]; observed_at=item["observed_at"]
   if not isinstance(oid,str) or not oid.strip() or len(oid)>100 or oid in seen: raise VerificationExecutionError("observation_id must be unique bounded text")
   if not isinstance(blob,bytes) or not blob: raise VerificationExecutionError("raw_output must be non-empty bytes")
   if not isinstance(summary,str) or not summary.strip() or len(summary)>2000: raise VerificationExecutionError("observation summary must be bounded text")
   datetime.fromisoformat(observed_at.replace("Z","+00:00")); seen.add(oid)
   object_digest=archive.put_object(blob); source_id="verification-source:"+hashlib.sha256((run_key+":"+oid).encode()).hexdigest()[:32]
   source=_record(source_id,"source",observed_at,{"name":executor_id,"version":executor_version},"verification_executor_raw_output",
    {"media_type":"application/octet-stream","byte_length":len(blob),"object_digest":object_digest,"acquisition_method":"injected_verification_executor","title":"Raw verification output"},
    [_ref(plan_record)])
   source_ref=_ref(source)
   evidence_id="verification-observation:"+hashlib.sha256((run_key+":"+oid).encode()).hexdigest()[:32]
   evidence=_record(evidence_id,"evidence",observed_at,{"name":executor_id,"version":executor_version},"verification_observation_capture",
    {"evidence_kind":"COMPUTATION","source_ref":source_ref,"locator":{"structured_path":oid},"excerpt_digest":object_digest,"collector":executor_id,"method_version":executor_version},
    [_ref(source)])
   outputs.extend([source,evidence]); observations.append({"observation_id":oid,"summary":summary,"observed_at":observed_at,"raw_digest":object_digest,"source_ref":source_ref,"evidence_ref":_ref(evidence)})
  assessment=evaluator(copy.deepcopy(plan),copy.deepcopy(observations))
  if not isinstance(assessment,dict) or not {"outcome","rationale"}.issubset(assessment) or set(assessment)-{"outcome","hypothesis_id","rationale"} or assessment["outcome"] not in OUTCOMES or not isinstance(assessment["rationale"],str) or not assessment["rationale"].strip() or len(assessment["rationale"])>3000:
   raise VerificationExecutionError("evaluator returned an invalid assessment")
  outcome=assessment["outcome"]; rationale=assessment["rationale"]
  if outcome in {"SUPPORTS_HYPOTHESIS","REFUTES_HYPOTHESIS"}:
   if set(assessment)!={"outcome","hypothesis_id","rationale"} or assessment["hypothesis_id"] not in {h["hypothesis_id"] for h in plan["hypotheses"]}: raise VerificationExecutionError("evaluator must identify a hypothesis present in the frozen plan")
  elif set(assessment)!={"outcome","rationale"}: raise VerificationExecutionError("inconclusive evaluator result must not select a hypothesis")
 except Exception as exc:
  execution_error=exc; env_digest=_digest(b"{}"); finished=_now(); outcome="EXECUTION_FAILED"
  rationale=(f"{type(exc).__name__}: {exc}")[:3000] or "Execution failed"
 observation_refs=[_ref(x) for x in outputs if x["record_type"]=="evidence"]
 plan_ref=_ref(plan_record)
 verification={"run_id":run_id,"plan_ref":plan_ref,"plan_digest":plan["plan_digest"],"executor_id":executor_id,"executor_version":executor_version,
  "environment_digest":env_digest,"started_at":started,"finished_at":finished,"outcome":outcome,"rationale":rationale,"observation_refs":observation_refs}
 if outcome in {"SUPPORTS_HYPOTHESIS","REFUTES_HYPOTHESIS"}: verification["hypothesis_id"]=assessment["hypothesis_id"]
 parents=[plan_ref]+[_ref(x) for x in outputs]
 event=_record(event_id,"learning_event",finished,{"name":"nca.verification_execution","version":"0.1"},"verification_execution",
  {"event_type":"VERIFY","input_digests":[plan_record["content_digest"],plan["plan_digest"],env_digest,reservation_digest],"output_refs":[_ref(x) for x in outputs],
   "method":"verification_execution","method_version":"0.1","evaluation_status":"FAIL" if outcome=="EXECUTION_FAILED" else ("PASS" if outcome=="SUPPORTS_HYPOTHESIS" else ("FAIL" if outcome=="REFUTES_HYPOTHESIS" else "INCONCLUSIVE")),"verification":verification},
  parents,reason="Execution outcome recorded; no claim is automatically promoted")
 outputs.append(event)
 try: validation=validate_record_set(records+outputs)
 except (TypeError,ValueError) as exc: raise VerificationExecutionError(f"verification output validation failed: {exc}") from exc
 blobs=[archive.put_record(x) for x in outputs]
 try:
  archive.append_verification_run_event(plan["plan_digest"],run_id,"RECORDED",{
   "finished_at":finished,"outcome":outcome,"record_ids":[x["record_id"] for x in outputs],
   "record_blob_digests":blobs,"object_digests":[x["payload"]["object_digest"] for x in outputs if x["record_type"]=="source"]})
 except (TypeError,ValueError) as exc:
  raise VerificationExecutionError(f"verification records archived but lifecycle finalization requires operator review: {exc}") from exc
 return {"run_id":run_id,"outcome":outcome,"rationale":rationale,"observation_count":len(observation_refs),
  "record_ids":[x["record_id"] for x in outputs],"record_blob_digests":blobs,"object_digests":[x["payload"]["object_digest"] for x in outputs if x["record_type"]=="source"],
  "validation":validation,"claims_promoted":False,"truth_assessment_performed":False}
