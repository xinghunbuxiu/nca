#!/usr/bin/env python3
"""Offline integrity export for a frozen SEG-11 P1 run; not a signature/custody service."""
import argparse, hashlib, json, os, re, stat, zipfile
from pathlib import Path, PurePosixPath
ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$"); INV="audit-inventory.json"
def sha(b): return hashlib.sha256(b).hexdigest()
def _fsync_file(path):
 fd=os.open(path,os.O_RDONLY)
 try: os.fsync(fd)
 finally: os.close(fd)
def _fsync_directory(path):
 fd=os.open(path,os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
 try: os.fsync(fd)
 finally: os.close(fd)
def canon(v): return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def safe(n):
 p=PurePosixPath(n); return bool(n) and not p.is_absolute() and "\\" not in n and all(x not in ("",".","..") for x in p.parts)
def check_events(raw):
 out=[]; prev="0"*64
 for i,line in enumerate(raw.splitlines(),1):
  e=json.loads(line.decode("utf-8","strict")); core={k:v for k,v in e.items() if k!="event_sha256"}
  if not isinstance(e,dict) or e.get("sequence")!=i or e.get("previous_event_sha256")!=prev or e.get("event_sha256")!=sha(canon(core)): raise ValueError("event sequence/hash chain invalid")
  prev=e["event_sha256"]; out.append(e)
 if [e.get("event_type") for e in out]!=["RUN_OPENED","RUN_FROZEN"]: raise ValueError("export requires OPENED -> FROZEN; export before unseal")
 return out
def collect(run,store):
 if run.is_symlink() or not run.is_dir() or store.is_symlink() or not store.is_dir(): raise ValueError("unsafe run/intake directory")
 files={}
 for n in ("frozen-manifest.json","events.jsonl"):
  p=run/n
  if p.is_symlink() or not p.is_file(): raise ValueError("missing/unsafe "+n)
  files[n]=p.read_bytes()
 ev=check_events(files["events.jsonl"]); mr=files["frozen-manifest.json"]; m=json.loads(mr.decode("utf-8","strict"))
 if m.get("schema")!="NCA-SEG11-P1-FROZEN-MANIFEST-01" or m.get("manifest_sha256")!=sha(canon({k:v for k,v in m.items() if k!="manifest_sha256"})): raise ValueError("manifest schema/digest invalid")
 if ev[0]["payload"].get("run_id")!=m.get("run_id") or ev[0]["payload"].get("package_sha256")!=m.get("package_sha256"): raise ValueError("run/package binding mismatch")
 fp=ev[1]["payload"]
 if fp.get("manifest_sha256")!=m["manifest_sha256"] or fp.get("manifest_file_sha256")!=sha(mr): raise ValueError("freeze event manifest binding mismatch")
 items=m.get("submissions")
 if not isinstance(items,list) or m.get("submission_count")!=len(items): raise ValueError("manifest count mismatch")
 seen=set()
 for x in items:
  sid=x.get("submission_id") if isinstance(x,dict) else None
  if not isinstance(sid,str) or not ID.fullmatch(sid) or sid in seen: raise ValueError("unsafe/duplicate submission ID")
  seen.add(sid); d=store/sid
  if d.is_symlink() or not d.is_dir(): raise ValueError("missing/unsafe submission directory")
  for fn,key in (("submission.json","raw_submission_sha256"),("receipt.json","receipt_sha256")):
   p=d/fn
   if p.is_symlink() or not p.is_file(): raise ValueError("missing/unsafe intake file")
   b=p.read_bytes()
   if sha(b)!=x.get(key) or (fn=="submission.json" and len(b)!=x.get("byte_length")): raise ValueError("intake digest/length mismatch")
   files[f"intake/{sid}/{fn}"]=b
 return files
def export(run,store,output):
 files=collect(run,store); inv={"schema":"NCA-SEG11-P1-AUDIT-INVENTORY-01","run_id":json.loads(files["frozen-manifest.json"])["run_id"],"entries":[{"path":n,"byte_length":len(b),"sha256":sha(b)} for n,b in sorted(files.items())],"excluded":["answer key","candidate identity mapping","evaluator identity","private source metadata"],"digest_profile":"SHA-256 exact entry bytes; inventory is unsigned"}
 parent_existed=output.parent.exists()
 output.parent.mkdir(parents=True,exist_ok=True)
 if not parent_existed: _fsync_directory(output.parent.parent)
 with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_STORED) as z:
  for n,b in sorted({**files,INV:canon(inv)+b"\n"}.items()):
   i=zipfile.ZipInfo(n,(1980,1,1,0,0,0)); i.compress_type=zipfile.ZIP_STORED; i.create_system=3; i.external_attr=(stat.S_IFREG|0o600)<<16; z.writestr(i,b)
 _fsync_file(output)
 _fsync_directory(output.parent)
 return {"output":str(output),"run_id":inv["run_id"],"entry_count":len(files),"archive_sha256":sha(output.read_bytes())}
def verify(archive):
 with zipfile.ZipFile(archive) as z:
  infos=z.infolist(); names=[i.filename for i in infos]
  if len(names)!=len(set(names)): raise ValueError("duplicate ZIP entry names")
  for i in infos:
   mode=i.external_attr>>16
   if not safe(i.filename) or stat.S_IFMT(mode) not in (0, stat.S_IFREG): raise ValueError("unsafe ZIP path/type")
  if INV not in names: raise ValueError("inventory missing")
  data={n:z.read(n) for n in names}
 inv=json.loads(data.pop(INV).decode("utf-8","strict"))
 if inv.get("schema")!="NCA-SEG11-P1-AUDIT-INVENTORY-01" or not isinstance(inv.get("entries"),list): raise ValueError("invalid inventory")
 expected={}
 for x in inv["entries"]:
  n=x.get("path") if isinstance(x,dict) else None
  if not isinstance(n,str) or not safe(n) or n in expected: raise ValueError("unsafe/duplicate inventory path")
  expected[n]=x
 if set(data)!=set(expected): raise ValueError("archive entries differ from inventory")
 for n,b in data.items():
  if len(b)!=expected[n].get("byte_length") or sha(b)!=expected[n].get("sha256"): raise ValueError("inventory digest/length mismatch: "+n)
 m=json.loads(data["frozen-manifest.json"].decode()); ev=check_events(data["events.jsonl"])
 if sha(canon({k:v for k,v in m.items() if k!="manifest_sha256"}))!=m.get("manifest_sha256"): raise ValueError("manifest digest mismatch")
 fp=ev[1]["payload"]
 if fp.get("manifest_sha256")!=m["manifest_sha256"] or fp.get("manifest_file_sha256")!=sha(data["frozen-manifest.json"]): raise ValueError("freeze binding mismatch")
 if inv.get("run_id")!=m.get("run_id"): raise ValueError("inventory run ID mismatch")
 for x in m.get("submissions",[]):
  sid=x["submission_id"]; a=data.get(f"intake/{sid}/submission.json"); r=data.get(f"intake/{sid}/receipt.json")
  if a is None or r is None or sha(a)!=x["raw_submission_sha256"] or sha(r)!=x["receipt_sha256"] or len(a)!=x["byte_length"]: raise ValueError("manifest intake binding mismatch")
 return {"ok":True,"run_id":m["run_id"],"submission_count":m["submission_count"],"entry_count":len(data),"archive_sha256":sha(archive.read_bytes()),"event_chain_head":ev[-1]["event_sha256"]}
def main():
 p=argparse.ArgumentParser(); s=p.add_subparsers(dest="cmd",required=True)
 e=s.add_parser("export"); e.add_argument("--run-dir",required=True,type=Path); e.add_argument("--intake-store",required=True,type=Path); e.add_argument("--output",required=True,type=Path)
 v=s.add_parser("verify"); v.add_argument("--archive",required=True,type=Path)
 a=p.parse_args(); print(json.dumps(export(a.run_dir,a.intake_store,a.output) if a.cmd=="export" else verify(a.archive),sort_keys=True))
if __name__=="__main__": main()
