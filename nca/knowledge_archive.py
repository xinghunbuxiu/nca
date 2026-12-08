"""Portable content-addressed archive for NCA knowledge records.

This is a local reference adapter and export/verification utility only. It is
not an authoritative Anchor, distributed lock, or transactional coordinator.
"""
from __future__ import annotations
import hashlib, io, json, os, re, stat, zipfile
from pathlib import Path
from typing import Any
from .knowledge_records import KnowledgeRecordError, canonical_record_bytes, loads_record, validate_record

ARCHIVE_SCHEMA="NCA-KNOWLEDGE-ARCHIVE"
ARCHIVE_VERSION="1.0.0"
HEX64=re.compile(r"^[0-9a-f]{64}$")

class KnowledgeArchiveError(ValueError): pass

def sha256_hex(data: bytes) -> str:
 return hashlib.sha256(data).hexdigest()

def canonical_json_bytes(value: Any) -> bytes:
 try:
  return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
 except (TypeError,ValueError) as exc:
  raise KnowledgeArchiveError(f"cannot serialize JSON: {exc}") from exc

def _strict_json(data: bytes) -> Any:
 def pairs_hook(pairs):
  result={}
  for key,value in pairs:
   if key in result: raise KnowledgeArchiveError(f"duplicate JSON key: {key!r}")
   result[key]=value
  return result
 try:
  def reject_constant(value): raise KnowledgeArchiveError(f"non-finite JSON number: {value}")
  return json.loads(data,object_pairs_hook=pairs_hook,parse_constant=reject_constant)
 except KnowledgeArchiveError: raise
 except (UnicodeDecodeError,json.JSONDecodeError) as exc:
  raise KnowledgeArchiveError(f"invalid JSON: {exc}") from exc

def _valid_digest(value: str) -> str:
 if not isinstance(value,str) or not value.startswith("sha256:") or not HEX64.fullmatch(value[7:]):
  raise KnowledgeArchiveError("invalid SHA-256 digest")
 return value[7:]

def _safe_member(name: str) -> None:
 if not isinstance(name,str) or not name or name.startswith(("/","\\")) or "\\" in name:
  raise KnowledgeArchiveError(f"unsafe archive path: {name!r}")
 if any(part in {"",".",".."} for part in name.split("/")):
  raise KnowledgeArchiveError(f"unsafe archive path: {name!r}")

def validate_record_set(records: list[dict]) -> dict:
 """Require a closed record set with unique IDs, valid typed/digested refs and acyclic provenance parents."""
 by_id={}
 for record in records:
  validate_record(record); rid=record["record_id"]
  if rid in by_id: raise KnowledgeArchiveError(f"duplicate record_id: {rid}")
  by_id[rid]=record
 refs=[]; parents={}
 def add(ref,path,allowed=None):
  if ref is not None: refs.append((ref,path,allowed))
 for r in records:
  rid=r["record_id"]; prov=r["provenance"]; parents[rid]=[x["record_id"] for x in prov.get("parents",[])]
  for x in prov.get("parents",[]): add(x,rid+".provenance.parents")
  for x in prov.get("source_refs",[]): add(x,rid+".provenance.source_refs",{"source"})
  if r["lifecycle"].get("event_ref"): add(r["lifecycle"]["event_ref"],rid+".lifecycle.event_ref",{"learning_event"})
  p=r["payload"]; k=r["record_type"]
  if k=="concept":
   for x in p.get("evidence_refs",[]): add(x,rid+".evidence_refs",{"evidence"})
   for x in p.get("successor_refs",[]): add(x,rid+".successor_refs",{"concept"})
  elif k=="claim":
   for key in ("supporting_evidence","counter_evidence"):
    for x in p.get(key,[]): add(x,rid+"."+key,{"evidence"})
   for x in p.get("uncertainty_refs",[]): add(x,rid+".uncertainty_refs",{"uncertainty"})
  elif k=="relation":
   add(p["subject"],rid+".subject"); add(p["object"],rid+".object")
   for x in p.get("evidence_refs",[]): add(x,rid+".evidence_refs",{"evidence"})
  elif k=="evidence": add(p["source_ref"],rid+".source_ref",{"source"})
  elif k=="uncertainty":
   add(p["target_ref"],rid+".target_ref")
   if p.get("confidence",{}).get("calibration_ref"): add(p["confidence"]["calibration_ref"],rid+".confidence.calibration_ref")
  elif k=="learning_event":
   for x in p.get("output_refs",[]): add(x,rid+".output_refs")
   if p.get("verification"):
    add(p["verification"]["plan_ref"],rid+".verification.plan_ref",{"uncertainty"})
    for x in p["verification"]["observation_refs"]: add(x,rid+".verification.observation_refs",{"evidence"})
   if p.get("result_ref"): add(p["result_ref"],rid+".result_ref")
  elif k=="correction":
   add(p["target_ref"],rid+".target_ref")
   if p.get("replacement_ref"): add(p["replacement_ref"],rid+".replacement_ref")
   for x in p.get("supporting_evidence",[]): add(x,rid+".supporting_evidence",{"evidence"})
  elif k=="snapshot":
   for x in p.get("included_records",[]): add(x,rid+".included_records")
 for r in records:
  if r["record_type"]=="learning_event" and r["payload"].get("verification"):
   v=r["payload"]["verification"]; target=by_id[v["plan_ref"]["record_id"]]
   plan=target["payload"].get("verification_plan")
   if plan is None or plan["plan_digest"]!=v["plan_digest"]: raise KnowledgeArchiveError(f"verification plan commitment mismatch at {r['record_id']}")
   if v["outcome"] in {"SUPPORTS_HYPOTHESIS","REFUTES_HYPOTHESIS"} and v["hypothesis_id"] not in {h["hypothesis_id"] for h in plan["hypotheses"]}:
    raise KnowledgeArchiveError(f"unknown hypothesis_id in verification result: {v['hypothesis_id']}")
 for ref,path,allowed in refs:
  target=by_id.get(ref["record_id"])
  if target is None: raise KnowledgeArchiveError(f"dangling reference at {path}: {ref['record_id']}")
  if target["record_type"]!=ref["record_type"]: raise KnowledgeArchiveError(f"reference type mismatch at {path}: {ref['record_id']}")
  if allowed and target["record_type"] not in allowed: raise KnowledgeArchiveError(f"reference target type not allowed at {path}: {target['record_type']}")
  if ref.get("digest") and ref["digest"]!=target["content_digest"]: raise KnowledgeArchiveError(f"reference digest mismatch at {path}: {ref['record_id']}")
 visiting=set(); visited=set()
 def visit(rid):
  if rid in visiting: raise KnowledgeArchiveError(f"provenance parent cycle detected at {rid}")
  if rid in visited: return
  visiting.add(rid)
  for parent in parents.get(rid,[]): visit(parent)
  visiting.remove(rid); visited.add(rid)
 for rid in by_id: visit(rid)
 return {"record_count":len(by_id),"reference_count":len(refs)}

class KnowledgeArchive:
 """Immutable object/record storage with deterministic ZIP export.

 The root is a disposable local adapter. Production authority and concurrent
 writes must be provided by the separately specified coordinator.
 """
 def __init__(self,root: str|Path):
  self.root=Path(root); self.objects=self.root/"objects"/"sha256"; self.records=self.root/"records"/"sha256"
  self.objects.mkdir(parents=True,exist_ok=True); self.records.mkdir(parents=True,exist_ok=True)

 def _put_immutable(self,path: Path,data: bytes,expected_hex: str) -> None:
  if sha256_hex(data)!=expected_hex: raise KnowledgeArchiveError("internal digest mismatch before write")
  path.parent.mkdir(parents=True,exist_ok=True)
  try: fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  except FileExistsError:
   existing=path.read_bytes()
   if existing!=data or sha256_hex(existing)!=expected_hex: raise KnowledgeArchiveError(f"immutable object collision or corruption: {path.name}")
   return
  with os.fdopen(fd,"wb") as stream:
   stream.write(data); stream.flush(); os.fsync(stream.fileno())


 def reserve_verification_run(self,plan_digest: str,run_id: str) -> str:
  """Atomically reserve a plan/run pair on this local filesystem.
  Not a distributed lock or lease. A crashed reservation remains occupied
  and requires explicit operator review; no unsafe automatic takeover.
  """
  _valid_digest(plan_digest)
  if not isinstance(run_id,str) or not run_id.strip() or len(run_id)>200:
   raise KnowledgeArchiveError("run_id must be bounded non-empty text")
  key=hashlib.sha256((plan_digest+":"+run_id).encode("utf-8")).hexdigest()
  path=self.root/"execution-runs"/"sha256"/(key+".json")
  data=canonical_json_bytes({"schema":"NCA-LOCAL-RUN-RESERVATION","version":"1.0","plan_digest":plan_digest,"run_id":run_id,"state":"RESERVED"})
  path.parent.mkdir(parents=True,exist_ok=True)
  try: fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  except FileExistsError as exc:
   existing=path.read_bytes()
   if existing!=data: raise KnowledgeArchiveError("verification run reservation collision or corruption") from exc
   raise KnowledgeArchiveError("verification run already reserved; inspect existing reservation before retry") from exc
  with os.fdopen(fd,"wb") as stream:
   stream.write(data); stream.flush(); os.fsync(stream.fileno())
  return "sha256:"+key

 def append_verification_run_event(self,plan_digest: str,run_id: str,state: str,details: dict|None=None) -> str:
  """Append one immutable lifecycle event for a previously reserved run."""
  _valid_digest(plan_digest)
  if not isinstance(run_id,str) or not run_id.strip() or len(run_id)>200:
   raise KnowledgeArchiveError("run_id must be bounded non-empty text")
  if state not in {"RUNNING","RECORDED"}:
   raise KnowledgeArchiveError("unsupported verification run lifecycle state")
  if details is None: details={}
  if not isinstance(details,dict): raise KnowledgeArchiveError("run event details must be an object")
  key=hashlib.sha256((plan_digest+":"+run_id).encode("utf-8")).hexdigest()
  base=self.root/"execution-runs"/"sha256"
  try: reserved=_strict_json((base/(key+".json")).read_bytes())
  except FileNotFoundError as exc: raise KnowledgeArchiveError("verification run reservation not found") from exc
  if not isinstance(reserved,dict) or reserved.get("plan_digest")!=plan_digest or reserved.get("run_id")!=run_id:
   raise KnowledgeArchiveError("verification run reservation identity mismatch")
  event_dir=base/(key+".events")
  running=event_dir/"running.json"
  if state=="RECORDED" and not running.is_file():
   raise KnowledgeArchiveError("cannot record outputs before RUNNING event")
  data=canonical_json_bytes({"schema":"NCA-LOCAL-RUN-EVENT","version":"1.0","plan_digest":plan_digest,
   "run_id":run_id,"state":state,"details":details})
  path=event_dir/("running.json" if state=="RUNNING" else "recorded.json")
  path.parent.mkdir(parents=True,exist_ok=True)
  try: fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  except FileExistsError as exc:
   raise KnowledgeArchiveError(f"verification run {state.lower()} event already exists") from exc
  with os.fdopen(fd,"wb") as stream:
   stream.write(data); stream.flush(); os.fsync(stream.fileno())
  return "sha256:"+sha256_hex(data)

 def get_verification_run_status(self,plan_digest: str,run_id: str) -> dict:
  """Inspect lifecycle events; RUNNING is ambiguous and is never reclaimed."""
  _valid_digest(plan_digest)
  if not isinstance(run_id,str) or not run_id.strip() or len(run_id)>200:
   raise KnowledgeArchiveError("run_id must be bounded non-empty text")
  key=hashlib.sha256((plan_digest+":"+run_id).encode("utf-8")).hexdigest()
  base=self.root/"execution-runs"/"sha256"
  try: reservation=_strict_json((base/(key+".json")).read_bytes())
  except FileNotFoundError as exc: raise KnowledgeArchiveError("verification run reservation not found") from exc
  if not isinstance(reservation,dict) or reservation.get("plan_digest")!=plan_digest or reservation.get("run_id")!=run_id:
   raise KnowledgeArchiveError("verification run reservation identity mismatch")
  event_dir=base/(key+".events"); events=[]
  for state,name in (("RUNNING","running.json"),("RECORDED","recorded.json")):
   path=event_dir/name
   if path.exists():
    event=_strict_json(path.read_bytes())
    if not isinstance(event,dict) or event.get("schema")!="NCA-LOCAL-RUN-EVENT" or event.get("version")!="1.0" or event.get("plan_digest")!=plan_digest or event.get("run_id")!=run_id or event.get("state")!=state or not isinstance(event.get("details"),dict):
     raise KnowledgeArchiveError(f"invalid verification run {state.lower()} event")
    events.append(event)
  if len(events)==2 and events[0]["state"]!="RUNNING":
   raise KnowledgeArchiveError("verification run lifecycle ordering is invalid")
  current="RECORDED" if events and events[-1]["state"]=="RECORDED" else ("RUNNING" if events else "RESERVED")
  resolution_path=base/(key+".resolution.json"); resolution=None
  if resolution_path.exists():
   resolution=_strict_json(resolution_path.read_bytes())
   if not isinstance(resolution,dict) or resolution.get("schema")!="NCA-LOCAL-RUN-RESOLUTION" or resolution.get("version")!="1.0" or resolution.get("plan_digest")!=plan_digest or resolution.get("run_id")!=run_id or resolution.get("decision") not in {"CONFIRM_COMPLETED","ABORT_CONFIRMED","AUTHORIZE_NEW_RUN"} or not isinstance(resolution.get("operator_id"),str) or not resolution["operator_id"].strip() or not isinstance(resolution.get("rationale"),str) or not resolution["rationale"].strip() or not isinstance(resolution.get("record_blob_digests"),list):
    raise KnowledgeArchiveError("invalid verification run resolution")
   if current not in {"RESERVED","RUNNING"}:
    raise KnowledgeArchiveError("resolution exists for a non-unresolved verification run")
   current={"CONFIRM_COMPLETED":"RESOLVED_COMPLETED","ABORT_CONFIRMED":"RESOLVED_ABORTED","AUTHORIZE_NEW_RUN":"RETRY_AUTHORIZED"}[resolution["decision"]]
  return {"state":current,"reservation_digest":"sha256:"+key,"events":events,"resolution":resolution}

 def resolve_verification_run(self,plan_digest: str,run_id: str,decision: str,operator_id: str,rationale: str,
  record_blob_digests: list[str]|None=None,new_run_id: str|None=None) -> str:
  """Append an operator-attested resolution; this does not authenticate operator_id."""
  _valid_digest(plan_digest)
  if not isinstance(run_id,str) or not run_id.strip() or len(run_id)>200:
   raise KnowledgeArchiveError("run_id must be bounded non-empty text")
  key=hashlib.sha256((plan_digest+":"+run_id).encode("utf-8")).hexdigest()
  path=self.root/"execution-runs"/"sha256"/(key+".resolution.json")
  if path.exists(): raise KnowledgeArchiveError("verification run already has an immutable resolution")
  status=self.get_verification_run_status(plan_digest,run_id)
  if status["state"] not in {"RESERVED","RUNNING"}:
   raise KnowledgeArchiveError("only unresolved RESERVED or RUNNING executions can be resolved")
  if decision not in {"CONFIRM_COMPLETED","ABORT_CONFIRMED","AUTHORIZE_NEW_RUN"}:
   raise KnowledgeArchiveError("unsupported verification run resolution")
  if not isinstance(operator_id,str) or not operator_id.strip() or len(operator_id)>200:
   raise KnowledgeArchiveError("operator_id must be bounded non-empty text")
  if not isinstance(rationale,str) or not rationale.strip() or len(rationale)>4000:
   raise KnowledgeArchiveError("resolution rationale must be bounded non-empty text")
  record_blob_digests=record_blob_digests or []
  if not isinstance(record_blob_digests,list) or any(not isinstance(x,str) for x in record_blob_digests):
   raise KnowledgeArchiveError("record_blob_digests must be a list of digests")
  if len(record_blob_digests)!=len(set(record_blob_digests)):
   raise KnowledgeArchiveError("duplicate record blob digest in resolution")
  if decision=="CONFIRM_COMPLETED":
   if not record_blob_digests: raise KnowledgeArchiveError("completed resolution requires archived record digests")
   for digest in record_blob_digests: self.get_record(digest)
   if new_run_id is not None: raise KnowledgeArchiveError("completed resolution cannot authorize a new run")
  elif decision=="ABORT_CONFIRMED":
   if record_blob_digests or new_run_id is not None:
    raise KnowledgeArchiveError("aborted resolution cannot carry completion records or a new run ID")
  else:
   if record_blob_digests: raise KnowledgeArchiveError("retry authorization cannot claim completion records")
   if not isinstance(new_run_id,str) or not new_run_id.strip() or len(new_run_id)>200 or new_run_id==run_id:
    raise KnowledgeArchiveError("retry authorization requires a distinct bounded new_run_id")
  payload={"schema":"NCA-LOCAL-RUN-RESOLUTION","version":"1.0","plan_digest":plan_digest,"run_id":run_id,
   "decision":decision,"operator_id":operator_id,"rationale":rationale,"record_blob_digests":record_blob_digests}
  if decision=="AUTHORIZE_NEW_RUN": payload["new_run_id"]=new_run_id
  data=canonical_json_bytes(payload); path.parent.mkdir(parents=True,exist_ok=True)
  try: fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  except FileExistsError as exc: raise KnowledgeArchiveError("verification run already has an immutable resolution") from exc
  with os.fdopen(fd,"wb") as stream:
   stream.write(data); stream.flush(); os.fsync(stream.fileno())
  return "sha256:"+sha256_hex(data)

 def put_object(self,data: bytes) -> str:
  if not isinstance(data,bytes): raise TypeError("object data must be bytes")
  h=sha256_hex(data); self._put_immutable(self.objects/h,data,h)
  return "sha256:"+h

 def get_object(self,digest: str) -> bytes:
  h=_valid_digest(digest); path=self.objects/h
  try: data=path.read_bytes()
  except FileNotFoundError as exc: raise KnowledgeArchiveError(f"object not found: {digest}") from exc
  if sha256_hex(data)!=h: raise KnowledgeArchiveError(f"object digest mismatch: {digest}")
  return data

 def put_record(self,record: dict) -> str:
  validate_record(record); data=canonical_record_bytes(record); h=sha256_hex(data)
  self._put_immutable(self.records/(h+".json"),data,h)
  return "sha256:"+h

 def get_record(self,blob_digest: str) -> dict:
  h=_valid_digest(blob_digest); path=self.records/(h+".json")
  try: data=path.read_bytes()
  except FileNotFoundError as exc: raise KnowledgeArchiveError(f"record blob not found: {blob_digest}") from exc
  if sha256_hex(data)!=h: raise KnowledgeArchiveError(f"record blob digest mismatch: {blob_digest}")
  try: return loads_record(data)
  except KnowledgeRecordError as exc: raise KnowledgeArchiveError(f"invalid stored record: {exc}") from exc

 def export_zip(self,record_blob_digests: list[str],object_digests: list[str],destination: str|Path) -> dict:
  if len(record_blob_digests)!=len(set(record_blob_digests)): raise KnowledgeArchiveError("duplicate record blob digest")
  if len(object_digests)!=len(set(object_digests)): raise KnowledgeArchiveError("duplicate object digest")
  record_entries=[]; members={}; seen_ids=set(); selected_records=[]
  for digest in sorted(record_blob_digests):
   h=_valid_digest(digest); record=self.get_record(digest)
   if record["record_id"] in seen_ids: raise KnowledgeArchiveError(f"duplicate record_id: {record['record_id']}")
   seen_ids.add(record["record_id"]); selected_records.append(record); data=canonical_record_bytes(record); path=f"records/sha256/{h}.json"; members[path]=data
   record_entries.append({"record_id":record["record_id"],"record_type":record["record_type"],"content_digest":record["content_digest"],"path":path,"byte_length":len(data),"blob_digest":"sha256:"+h})
  object_entries=[]; object_set=set(object_digests)
  for digest in sorted(object_digests):
   h=_valid_digest(digest); data=self.get_object(digest); path=f"objects/sha256/{h}"; members[path]=data
   object_entries.append({"digest":digest,"path":path,"byte_length":len(data)})
  object_lengths={e["digest"]:e["byte_length"] for e in object_entries}; referenced_objects=set()
  for digest in record_blob_digests:
   record=self.get_record(digest)
   if record["access"]["classification"] not in {"PUBLIC","INTERNAL"}:
    raise KnowledgeArchiveError(f"plaintext export denied for {record['access']['classification']} record: {record['record_id']}")
   if record["record_type"]=="source":
    source_digest=record["payload"]["object_digest"]; referenced_objects.add(source_digest)
    if source_digest not in object_set: raise KnowledgeArchiveError(f"source object missing from export: {source_digest}")
    if object_lengths[source_digest]!=record["payload"]["byte_length"]: raise KnowledgeArchiveError(f"source object length mismatch: {record['record_id']}")
  if object_set!=referenced_objects: raise KnowledgeArchiveError("export contains unreferenced objects or omits referenced objects")
  validate_record_set(selected_records)
  manifest={"schema":ARCHIVE_SCHEMA,"schema_version":ARCHIVE_VERSION,"records":record_entries,"objects":object_entries}
  manifest_bytes=canonical_json_bytes(manifest); target=Path(destination); target.parent.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_STORED) as archive:
   self._write_zip_member(archive,"export-manifest.json",manifest_bytes)
   for name in sorted(members): self._write_zip_member(archive,name,members[name])
  return {"path":str(target),"record_count":len(record_entries),"object_count":len(object_entries),"manifest_digest":"sha256:"+sha256_hex(manifest_bytes),"archive_digest":"sha256:"+sha256_hex(target.read_bytes()),"byte_length":target.stat().st_size}

 def restore_zip(self,source: str|Path|bytes) -> dict:
  """Verify then restore immutable objects/records into this local adapter."""
  verified=self.verify_zip(source); raw=source if isinstance(source,bytes) else Path(source).read_bytes()
  with zipfile.ZipFile(io.BytesIO(raw),"r") as archive:
   manifest=_strict_json(archive.read("export-manifest.json")); restored_objects=[]; restored_records=[]
   for entry in manifest["objects"]:
    digest=self.put_object(archive.read(entry["path"]))
    if digest!=entry["digest"]: raise KnowledgeArchiveError(f"restored object digest changed: {entry['path']}")
    restored_objects.append(digest)
   for entry in manifest["records"]:
    record=loads_record(archive.read(entry["path"])); digest=self.put_record(record)
    if digest!=entry["blob_digest"]: raise KnowledgeArchiveError(f"restored record blob digest changed: {entry['path']}")
    restored_records.append(digest)
  return {"valid":True,"restored_record_count":len(restored_records),"restored_object_count":len(restored_objects),"archive_digest":verified["archive_digest"],"record_blob_digests":restored_records,"object_digests":restored_objects}

 @staticmethod
 def _write_zip_member(archive: zipfile.ZipFile,name: str,data: bytes) -> None:
  info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_STORED; info.create_system=3; info.external_attr=(stat.S_IFREG|0o644)<<16
  archive.writestr(info,data)

 @staticmethod
 def verify_zip(source: str|Path|bytes) -> dict:
  raw=source if isinstance(source,bytes) else Path(source).read_bytes()
  try: archive=zipfile.ZipFile(io.BytesIO(raw),"r")
  except (zipfile.BadZipFile,OSError) as exc: raise KnowledgeArchiveError(f"invalid ZIP archive: {exc}") from exc
  with archive:
   infos=archive.infolist(); names=[x.filename for x in infos]
   if len(names)!=len(set(names)): raise KnowledgeArchiveError("duplicate ZIP member names")
   for item in infos:
    _safe_member(item.filename); mode=item.external_attr>>16
    if stat.S_ISLNK(mode): raise KnowledgeArchiveError(f"symlink member rejected: {item.filename}")
    if item.compress_type!=zipfile.ZIP_STORED: raise KnowledgeArchiveError(f"unexpected compression method: {item.filename}")
   if not names or names[0]!="export-manifest.json": raise KnowledgeArchiveError("manifest must be the first ZIP member")
   try: manifest_bytes=archive.read("export-manifest.json")
   except KeyError as exc: raise KnowledgeArchiveError("manifest missing") from exc
   manifest=_strict_json(manifest_bytes)
   if canonical_json_bytes(manifest)!=manifest_bytes: raise KnowledgeArchiveError("manifest is not in canonical byte form")
   if not isinstance(manifest,dict) or set(manifest)!={"schema","schema_version","records","objects"}: raise KnowledgeArchiveError("manifest has invalid fields")
   if manifest["schema"]!=ARCHIVE_SCHEMA or manifest["schema_version"]!=ARCHIVE_VERSION: raise KnowledgeArchiveError("unsupported archive schema/version")
   if not isinstance(manifest["records"],list) or not isinstance(manifest["objects"],list): raise KnowledgeArchiveError("manifest records/objects must be arrays")
   expected={"export-manifest.json"}; record_ids=set(); verified_records=[]
   for i,e in enumerate(manifest["records"]):
    if not isinstance(e,dict) or set(e)!={"record_id","record_type","content_digest","path","byte_length","blob_digest"}: raise KnowledgeArchiveError(f"invalid record manifest entry {i}")
    h=_valid_digest(e["blob_digest"]); path=f"records/sha256/{h}.json"
    if e["path"]!=path: raise KnowledgeArchiveError(f"record path does not match digest: {e['path']}")
    _safe_member(path)
    if e["record_id"] in record_ids: raise KnowledgeArchiveError(f"duplicate record_id: {e['record_id']}")
    record_ids.add(e["record_id"])
    try: data=archive.read(path)
    except KeyError as exc: raise KnowledgeArchiveError(f"record member missing: {path}") from exc
    if len(data)!=e["byte_length"] or sha256_hex(data)!=h: raise KnowledgeArchiveError(f"record blob integrity failure: {path}")
    try: record=loads_record(data)
    except KnowledgeRecordError as exc: raise KnowledgeArchiveError(f"invalid record {path}: {exc}") from exc
    if (record["record_id"]!=e["record_id"] or record["record_type"]!=e["record_type"] or record["content_digest"]!=e["content_digest"]): raise KnowledgeArchiveError(f"record metadata mismatch: {path}")
    verified_records.append(record); expected.add(path)
   object_digests=set(); object_lengths={}
   for i,e in enumerate(manifest["objects"]):
    if not isinstance(e,dict) or set(e)!={"digest","path","byte_length"}: raise KnowledgeArchiveError(f"invalid object manifest entry {i}")
    h=_valid_digest(e["digest"]); path=f"objects/sha256/{h}"
    if e["path"]!=path: raise KnowledgeArchiveError(f"object path does not match digest: {e['path']}")
    _safe_member(path)
    if e["digest"] in object_digests: raise KnowledgeArchiveError(f"duplicate object digest: {e['digest']}")
    object_digests.add(e["digest"])
    try: data=archive.read(path)
    except KeyError as exc: raise KnowledgeArchiveError(f"object member missing: {path}") from exc
    if len(data)!=e["byte_length"] or sha256_hex(data)!=h: raise KnowledgeArchiveError(f"object integrity failure: {path}")
    object_lengths[e["digest"]]=e["byte_length"]; expected.add(path)
   if set(names)!=expected:
    raise KnowledgeArchiveError(f"ZIP member set mismatch; unexpected={sorted(set(names)-expected)}, missing={sorted(expected-set(names))}")
   referenced_objects=set()
   for e in manifest["records"]:
    if e["record_type"]=="source":
     record=loads_record(archive.read(e["path"])); digest=record["payload"]["object_digest"]; referenced_objects.add(digest)
     if digest not in object_digests: raise KnowledgeArchiveError(f"source object not included: {record['record_id']}")
     if object_lengths[digest]!=record["payload"]["byte_length"]: raise KnowledgeArchiveError(f"source object length mismatch: {record['record_id']}")
   if referenced_objects!=object_digests: raise KnowledgeArchiveError("archive contains unreferenced objects")
   validate_record_set(verified_records)
   return {"valid":True,"record_count":len(manifest["records"]),"object_count":len(manifest["objects"]),"manifest_digest":"sha256:"+sha256_hex(manifest_bytes),"archive_digest":"sha256:"+sha256_hex(raw),"byte_length":len(raw)}
