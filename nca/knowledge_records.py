"""Dependency-free structural and integrity validation for NCA knowledge records.

This validates portable record envelopes; it is not a database, trust anchor,
signature verifier, or distributed transaction coordinator.
"""
from __future__ import annotations
import hashlib, json, re
from datetime import datetime
from typing import Any

SCHEMA_ID = "NCA-KNOWLEDGE-RECORD"
SCHEMA_VERSION = "1.0.0"
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
RECORD_TYPES = {"source","concept","claim","relation","evidence","uncertainty","learning_event","correction","snapshot"}
LIFECYCLE_STATES = {"RECEIVED","INGESTED","EXTRACTED","UNDER_REVIEW","ACCEPTED","DISPUTED","REJECTED","SUPERSEDED","RETRACTED"}
ACCESS_CLASSES = {"PUBLIC","INTERNAL","PRIVATE","RESTRICTED"}
RETENTION_CLASSES = {"PERMANENT_RESEARCH","LONG_TERM","STANDARD","EPHEMERAL","LEGAL_HOLD"}
PAYLOAD_REQUIRED = {
 "source":{"media_type","byte_length","object_digest","acquisition_method"},
 "concept":{"preferred_label","language"},
 "claim":{"proposition","claim_kind","scope"},
 "relation":{"subject","predicate","object"},
 "evidence":{"evidence_kind","source_ref","locator"},
 "uncertainty":{"target_ref","uncertainty_kind","reason"},
 "learning_event":{"event_type","input_digests","output_refs","method"},
 "correction":{"target_ref","action","reason"},
 "snapshot":{"anchor_revision","event_head","included_records","filter_policy"},
}
PAYLOAD_ALLOWED = {
 "source":PAYLOAD_REQUIRED["source"]|{"title","language","origin_uri","provenance_note"},
 "concept":PAYLOAD_REQUIRED["concept"]|{"aliases","definition","scope","evidence_refs","successor_refs"},
 "claim":PAYLOAD_REQUIRED["claim"]|{"qualifiers","supporting_evidence","counter_evidence","uncertainty_refs","evaluation_method"},
 "relation":PAYLOAD_REQUIRED["relation"]|{"scope","evidence_refs"},
 "evidence":PAYLOAD_REQUIRED["evidence"]|{"excerpt_digest","collector","method_version","independence_status"},
 "uncertainty":PAYLOAD_REQUIRED["uncertainty"]|{"missing_information","resolution_criteria","competing_interpretations","confidence","verification_plan"},
 "learning_event":PAYLOAD_REQUIRED["learning_event"]|{"method_version","model_version","parameters_digest","evaluation_status","result_ref","verification"},
 "correction":PAYLOAD_REQUIRED["correction"]|{"replacement_ref","supporting_evidence","reviewer_ref"},
 "snapshot":PAYLOAD_REQUIRED["snapshot"]|{"schema_versions","index_build"},
}
TOP_REQUIRED={"schema","schema_version","record_id","record_type","created_at","origin_node","producer","provenance","access","retention","lifecycle","content_digest","payload"}
REF_TYPES=RECORD_TYPES

class KnowledgeRecordError(ValueError): pass

def _fail(path: str, message: str) -> None:
 raise KnowledgeRecordError(f"{path}: {message}")

def _obj(v: Any, path: str, req: set[str], allowed: set[str]) -> dict:
 if not isinstance(v,dict): _fail(path,"must be an object")
 missing=req-v.keys(); extra=v.keys()-allowed
 if missing: _fail(path,f"missing fields: {', '.join(sorted(missing))}")
 if extra: _fail(path,f"unknown fields: {', '.join(sorted(extra))}")
 return v

def _str(v: Any,path: str,nonempty=False,maximum=10000) -> None:
 if not isinstance(v,str) or (nonempty and not v.strip()) or len(v)>maximum: _fail(path,"invalid string")

def _int(v: Any,path: str,minimum=0) -> None:
 if isinstance(v,bool) or not isinstance(v,int) or v<minimum: _fail(path,f"must be an integer >= {minimum}")

def _enum(v: Any,path: str,values: set[str]) -> None:
 if not isinstance(v,str) or v not in values: _fail(path,f"must be one of {sorted(values)}")

def _digest(v: Any,path: str) -> None:
 if not isinstance(v,str) or not DIGEST_RE.fullmatch(v): _fail(path,"must be sha256:<64 lowercase hex characters>")

def _id(v: Any,path: str) -> None:
 if not isinstance(v,str) or not ID_RE.fullmatch(v): _fail(path,"invalid record identifier")

def _timestamp(v: Any,path: str) -> None:
 _str(v,path,True,100)
 if "T" not in v: _fail(path,"must include a date and time")
 try: datetime.fromisoformat(v.replace("Z","+00:00"))
 except ValueError: _fail(path,"must be an ISO-8601 date-time")

def _ref(v: Any,path: str) -> None:
 r=_obj(v,path,{"record_id","record_type"},{"record_id","record_type","version","digest"})
 _id(r["record_id"],path+".record_id"); _enum(r["record_type"],path+".record_type",REF_TYPES)
 if "version" in r: _str(r["version"],path+".version",True,64)
 if "digest" in r: _digest(r["digest"],path+".digest")

def _refs(v: Any,path: str) -> None:
 if not isinstance(v,list): _fail(path,"must be an array")
 seen=set()
 for i,x in enumerate(v):
  _ref(x,f"{path}[{i}]"); key=(x["record_id"],x["record_type"],x.get("version"),x.get("digest"))
  if key in seen: _fail(path,"duplicate reference")
  seen.add(key)

def _digest_list(v: Any,path: str) -> None:
 if not isinstance(v,list): _fail(path,"must be an array")
 seen=set()
 for i,x in enumerate(v):
  _digest(x,f"{path}[{i}]")
  if x in seen: _fail(path,"duplicate digest")
  seen.add(x)

def canonical_record_bytes(record: dict, *, omit_content_digest=False) -> bytes:
 """NCA-CJSON-1: UTF-8, sorted keys, compact separators, Unicode preserved,
 no Unicode normalization, non-finite numbers forbidden."""
 value=dict(record)
 if omit_content_digest: value.pop("content_digest",None)
 try: text=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
 except (TypeError,ValueError) as exc: raise KnowledgeRecordError(f"record: cannot canonicalize JSON: {exc}") from exc
 return text.encode("utf-8")

def calculate_verification_plan_digest(plan: dict) -> str:
 """Commit to a verification plan independently of its enclosing record."""
 if not isinstance(plan,dict): raise KnowledgeRecordError("verification_plan: must be an object")
 value=dict(plan); value.pop("plan_digest",None)
 try: raw=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
 except (TypeError,ValueError) as exc: raise KnowledgeRecordError(f"verification_plan: cannot canonicalize: {exc}") from exc
 return "sha256:"+hashlib.sha256(raw).hexdigest()

def calculate_content_digest(record: dict) -> str:
 return "sha256:"+hashlib.sha256(canonical_record_bytes(record,omit_content_digest=True)).hexdigest()

def validate_record(record: Any, *, verify_digest=True) -> dict:
 r=_obj(record,"record",TOP_REQUIRED,TOP_REQUIRED|{"observed_at"})
 if r["schema"]!=SCHEMA_ID: _fail("schema","unsupported schema identifier")
 if r["schema_version"]!=SCHEMA_VERSION: _fail("schema_version",f"unsupported schema version: {r['schema_version']!r}")
 _id(r["record_id"],"record_id"); kind=r["record_type"]; _enum(kind,"record_type",RECORD_TYPES)
 _timestamp(r["created_at"],"created_at")
 if "observed_at" in r: _timestamp(r["observed_at"],"observed_at")
 _id(r["origin_node"],"origin_node")
 p=_obj(r["producer"],"producer",{"name","version"},{"name","version","identity_ref"})
 _str(p["name"],"producer.name",True,200); _str(p["version"],"producer.version",True,100)
 if "identity_ref" in p: _str(p["identity_ref"],"producer.identity_ref",False,500)
 p=_obj(r["provenance"],"provenance",{"method"},{"method","method_version","parents","source_refs"})
 _str(p["method"],"provenance.method",True,200)
 if "method_version" in p: _str(p["method_version"],"provenance.method_version",False,100)
 for k in ("parents","source_refs"):
  if k in p: _refs(p[k],"provenance."+k)
 p=_obj(r["access"],"access",{"classification"},{"classification","audiences"})
 _enum(p["classification"],"access.classification",ACCESS_CLASSES)
 if "audiences" in p:
  a=p["audiences"]
  if not isinstance(a,list) or any(not isinstance(x,str) or not x for x in a): _fail("access.audiences","must be an array of non-empty strings")
  if len(a)!=len(set(a)): _fail("access.audiences","duplicate audience")
 p=_obj(r["retention"],"retention",{"class"},{"class","delete_after","policy_id"})
 _enum(p["class"],"retention.class",RETENTION_CLASSES)
 if "delete_after" in p: _timestamp(p["delete_after"],"retention.delete_after")
 if "policy_id" in p: _str(p["policy_id"],"retention.policy_id",False,200)
 p=_obj(r["lifecycle"],"lifecycle",{"state"},{"state","event_ref","reason"})
 _enum(p["state"],"lifecycle.state",LIFECYCLE_STATES)
 if "event_ref" in p: _ref(p["event_ref"],"lifecycle.event_ref")
 if "reason" in p: _str(p["reason"],"lifecycle.reason",False,2000)
 _digest(r["content_digest"],"content_digest")
 p=_obj(r["payload"],"payload",PAYLOAD_REQUIRED[kind],PAYLOAD_ALLOWED[kind])
 _validate_payload(kind,p)
 if verify_digest:
  expected=calculate_content_digest(r)
  if r["content_digest"]!=expected: _fail("content_digest",f"mismatch; expected {expected}")
 return r

def _validate_payload(k: str,p: dict) -> None:
 path="payload"
 if k=="source":
  _str(p["media_type"],path+".media_type",True,200); _int(p["byte_length"],path+".byte_length"); _digest(p["object_digest"],path+".object_digest"); _str(p["acquisition_method"],path+".acquisition_method",True,200)
  for key,limit in (("title",1000),("language",35),("origin_uri",4000),("provenance_note",4000)):
   if key in p: _str(p[key],path+"."+key,False,limit)
 elif k=="concept":
  _str(p["preferred_label"],path+".preferred_label",True,1000); _str(p["language"],path+".language",True,35)
  if "aliases" in p:
   a=p["aliases"]
   if not isinstance(a,list) or any(not isinstance(x,str) or not x for x in a): _fail(path+".aliases","must be an array of non-empty strings")
   if len(a)!=len(set(a)): _fail(path+".aliases","duplicate values are not allowed")
  for key in ("definition","scope"):
   if key in p: _str(p[key],path+"."+key,False,10000)
  for key in ("evidence_refs","successor_refs"):
   if key in p: _refs(p[key],path+"."+key)
 elif k=="claim":
  _str(p["proposition"],path+".proposition",True); _enum(p["claim_kind"],path+".claim_kind",{"SOURCE_ASSERTION","NCA_INFERENCE","OBSERVATION","HYPOTHESIS","QUESTION"}); _str(p["scope"],path+".scope",False,4000)
  for key in ("supporting_evidence","counter_evidence","uncertainty_refs"):
   if key in p: _refs(p[key],path+"."+key)
  if "evaluation_method" in p: _str(p["evaluation_method"],path+".evaluation_method",False,200)
  if "qualifiers" in p and not isinstance(p["qualifiers"],dict): _fail(path+".qualifiers","must be an object")
 elif k=="relation":
  _ref(p["subject"],path+".subject"); _str(p["predicate"],path+".predicate",True,200); _ref(p["object"],path+".object")
  if "scope" in p: _str(p["scope"],path+".scope",False,4000)
  if "evidence_refs" in p: _refs(p["evidence_refs"],path+".evidence_refs")
 elif k=="evidence":
  _enum(p["evidence_kind"],path+".evidence_kind",{"SOURCE_STATEMENT","DIRECT_OBSERVATION","COMPUTATION","TEST","HUMAN_REVIEW","OTHER"}); _ref(p["source_ref"],path+".source_ref")
  loc=_obj(p["locator"],path+".locator",set(),{"byte_start","byte_end","page","paragraph","timestamp","structured_path"})
  for key in ("byte_start","byte_end"):
   if key in loc: _int(loc[key],path+".locator."+key)
  for key in ("page","paragraph"):
   if key in loc: _int(loc[key],path+".locator."+key,1)
  if "timestamp" in loc: _timestamp(loc["timestamp"],path+".locator.timestamp")
  if "structured_path" in loc: _str(loc["structured_path"],path+".locator.structured_path",False,2000)
  if "byte_start" in loc and "byte_end" in loc and loc["byte_end"]<loc["byte_start"]: _fail(path+".locator","byte_end must be >= byte_start")
  if "excerpt_digest" in p: _digest(p["excerpt_digest"],path+".excerpt_digest")
  for key in ("collector","method_version"):
   if key in p: _str(p[key],path+"."+key,False,200)
  if "independence_status" in p: _enum(p["independence_status"],path+".independence_status",{"UNKNOWN","SUPPORTED","DISPROVEN"})
 elif k=="uncertainty":
  _ref(p["target_ref"],path+".target_ref"); _enum(p["uncertainty_kind"],path+".uncertainty_kind",{"AMBIGUITY","INSUFFICIENT_EVIDENCE","CONFLICT","SCOPE_UNCLEAR","SOURCE_QUALITY","OTHER"}); _str(p["reason"],path+".reason",True,5000)
  for key in ("missing_information","resolution_criteria","competing_interpretations"):
   if key in p:
    if not isinstance(p[key],list) or any(not isinstance(x,str) for x in p[key]): _fail(path+"."+key,"must be an array of strings")
    if len(p[key])!=len(set(p[key])): _fail(path+"."+key,"duplicate values are not allowed")
  if "verification_plan" in p:
   plan=_obj(p["verification_plan"],path+".verification_plan",{"plan_version","experiment_type","hypotheses","independent_variables","dependent_variables","controlled_variables","protocol","decision_rule","safety_constraints","plan_digest"},{"plan_version","experiment_type","hypotheses","independent_variables","dependent_variables","controlled_variables","protocol","decision_rule","safety_constraints","plan_digest"})
   if plan["plan_version"]!="1.0": _fail(path+".verification_plan.plan_version","unsupported plan version")
   _digest(plan["plan_digest"],path+".verification_plan.plan_digest")
   if plan["plan_digest"]!=calculate_verification_plan_digest(plan): _fail(path+".verification_plan.plan_digest","commitment mismatch")
   _enum(plan["experiment_type"],path+".verification_plan.experiment_type",{"OBSERVATIONAL","INTERVENTIONAL","COMPUTATIONAL","SIMULATION"})
   hs=plan["hypotheses"]
   if not isinstance(hs,list) or not 2<=len(hs)<=12: _fail(path+".verification_plan.hypotheses","must contain 2 to 12 hypotheses")
   ids=set(); predictions=set()
   for i,h in enumerate(hs):
    h=_obj(h,f"{path}.verification_plan.hypotheses[{i}]",{"hypothesis_id","proposition","expected_observation"},{"hypothesis_id","proposition","expected_observation"})
    for field,limit in (("hypothesis_id",100),("proposition",2000),("expected_observation",2000)): _str(h[field],f"{path}.verification_plan.hypotheses[{i}].{field}",True,limit)
    if h["hypothesis_id"] in ids: _fail(path+".verification_plan.hypotheses","duplicate hypothesis_id")
    ids.add(h["hypothesis_id"]); predictions.add(h["expected_observation"].strip().casefold())
   if len(predictions)<2: _fail(path+".verification_plan.hypotheses","hypotheses must predict distinguishable observations")
   for field,minimum in (("independent_variables",1),("dependent_variables",1),("controlled_variables",0),("protocol",2),("safety_constraints",0)):
    values=plan[field]
    if not isinstance(values,list) or len(values)<minimum or any(not isinstance(x,str) or not x.strip() for x in values): _fail(path+".verification_plan."+field,"invalid array")
    if len(values)!=len(set(values)): _fail(path+".verification_plan."+field,"duplicate values")
   _str(plan["decision_rule"],path+".verification_plan.decision_rule",True,3000)
  if "confidence" in p:
   c=_obj(p["confidence"],path+".confidence",{"value","method"},{"value","method","calibration_ref"})
   if isinstance(c["value"],bool) or not isinstance(c["value"],(int,float)) or not 0<=c["value"]<=1: _fail(path+".confidence.value","must be a number in [0,1]")
   _str(c["method"],path+".confidence.method",True,500)
   if "calibration_ref" in c: _ref(c["calibration_ref"],path+".confidence.calibration_ref")
 elif k=="learning_event":
  _enum(p["event_type"],path+".event_type",{"INGEST","EXTRACT","REVIEW","EVALUATE","VERIFY","CORRECT","RETRIEVE","SNAPSHOT"}); _digest_list(p["input_digests"],path+".input_digests"); _refs(p["output_refs"],path+".output_refs"); _str(p["method"],path+".method",True,200)
  for key in ("method_version","model_version"):
   if key in p: _str(p[key],path+"."+key,False,200)
  if "parameters_digest" in p: _digest(p["parameters_digest"],path+".parameters_digest")
  if "evaluation_status" in p: _enum(p["evaluation_status"],path+".evaluation_status",{"PASS","FAIL","PARTIAL","INCONCLUSIVE","PENDING"})
  if "result_ref" in p: _ref(p["result_ref"],path+".result_ref")
  if "verification" in p:
   v=_obj(p["verification"],path+".verification",{"run_id","plan_ref","plan_digest","executor_id","executor_version","environment_digest","started_at","finished_at","outcome","rationale","observation_refs","hypothesis_id"},{"run_id","plan_ref","plan_digest","executor_id","executor_version","environment_digest","started_at","finished_at","outcome","rationale","observation_refs","hypothesis_id"})
   _str(v["run_id"],path+".verification.run_id",True,200); _ref(v["plan_ref"],path+".verification.plan_ref")
   if v["plan_ref"]["record_type"]!="uncertainty": _fail(path+".verification.plan_ref","must reference an uncertainty record")
   _digest(v["plan_digest"],path+".verification.plan_digest"); _str(v["executor_id"],path+".verification.executor_id",True,200); _str(v["executor_version"],path+".verification.executor_version",True,100)
   _digest(v["environment_digest"],path+".verification.environment_digest"); _timestamp(v["started_at"],path+".verification.started_at"); _timestamp(v["finished_at"],path+".verification.finished_at")
   _enum(v["outcome"],path+".verification.outcome",{"SUPPORTS_HYPOTHESIS","REFUTES_HYPOTHESIS","INCONCLUSIVE","EXECUTION_FAILED"})
   if v["outcome"] in {"SUPPORTS_HYPOTHESIS","REFUTES_HYPOTHESIS"}: _str(v.get("hypothesis_id"),path+".verification.hypothesis_id",True,100)
   elif "hypothesis_id" in v: _fail(path+".verification.hypothesis_id","only valid for a discriminated hypothesis outcome")
   _str(v["rationale"],path+".verification.rationale",True,3000); _refs(v["observation_refs"],path+".verification.observation_refs")
   if any(x["record_type"]!="evidence" for x in v["observation_refs"]): _fail(path+".verification.observation_refs","must reference evidence records")
 elif k=="correction":
  _ref(p["target_ref"],path+".target_ref"); _enum(p["action"],path+".action",{"SUPERSEDE","RETRACT","DISPUTE","REINSTATE"}); _str(p["reason"],path+".reason",True,5000)
  if "replacement_ref" in p: _ref(p["replacement_ref"],path+".replacement_ref")
  if "supporting_evidence" in p: _refs(p["supporting_evidence"],path+".supporting_evidence")
  if "reviewer_ref" in p: _str(p["reviewer_ref"],path+".reviewer_ref",False,500)
 elif k=="snapshot":
  _int(p["anchor_revision"],path+".anchor_revision"); _digest(p["event_head"],path+".event_head"); _refs(p["included_records"],path+".included_records"); _str(p["filter_policy"],path+".filter_policy",True,2000)
  if "schema_versions" in p:
   v=p["schema_versions"]
   if not isinstance(v,list) or any(not isinstance(x,str) for x in v): _fail(path+".schema_versions","must be an array of strings")
   if len(v)!=len(set(v)): _fail(path+".schema_versions","duplicate schema versions")
  if "index_build" in p:
   b=_obj(p["index_build"],path+".index_build",set(),{"engine","version","config_digest","source_head"})
   for key in ("engine","version"):
    if key in b: _str(b[key],path+".index_build."+key,False,200)
   for key in ("config_digest","source_head"):
    if key in b: _digest(b[key],path+".index_build."+key)

def seal_record(record: dict) -> dict:
 row=dict(record); row["content_digest"]="sha256:"+"0"*64
 validate_record(row,verify_digest=False); row["content_digest"]=calculate_content_digest(row); validate_record(row)
 return row

def loads_record(data: bytes|str) -> dict:
 def pairs_hook(pairs):
  result={}
  for key,value in pairs:
   if key in result: raise KnowledgeRecordError(f"JSON: duplicate object key {key!r}")
   result[key]=value
  return result
 try:
  parsed=json.loads(data,object_pairs_hook=pairs_hook,parse_constant=lambda x:_fail("JSON",f"invalid number {x}"))
 except KnowledgeRecordError: raise
 except (UnicodeDecodeError,json.JSONDecodeError,TypeError) as exc: raise KnowledgeRecordError(f"JSON: invalid input: {exc}") from exc
 return validate_record(parsed)
