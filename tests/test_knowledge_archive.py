import hashlib, tempfile, unittest, warnings, zipfile
from pathlib import Path
from nca.knowledge_archive import KnowledgeArchive, KnowledgeArchiveError, validate_record_set
from nca.knowledge_records import seal_record

def make_source_record(data,classification="INTERNAL"):
 return {"schema":"NCA-KNOWLEDGE-RECORD","schema_version":"1.0.0","record_id":"source:archive-fixture","record_type":"source","created_at":"2026-12-07T10:00:00Z","origin_node":"worker:test","producer":{"name":"archive-test","version":"1"},"provenance":{"method":"test-upload"},"access":{"classification":classification},"retention":{"class":"STANDARD"},"lifecycle":{"state":"INGESTED"},"content_digest":"sha256:"+"0"*64,"payload":{"media_type":"text/plain","byte_length":len(data),"object_digest":"sha256:"+hashlib.sha256(data).hexdigest(),"acquisition_method":"test"}}

def generic_record(record_id,record_type,payload,parents=None):
 row={"schema":"NCA-KNOWLEDGE-RECORD","schema_version":"1.0.0","record_id":record_id,"record_type":record_type,"created_at":"2026-12-07T10:00:00Z","origin_node":"worker:test","producer":{"name":"archive-test","version":"1"},"provenance":{"method":"test","parents":parents or []},"access":{"classification":"INTERNAL"},"retention":{"class":"STANDARD"},"lifecycle":{"state":"UNDER_REVIEW"},"content_digest":"sha256:"+"0"*64,"payload":payload}
 return seal_record(row)

class KnowledgeArchiveTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name); self.archive=KnowledgeArchive(self.root/"store"); self.source_bytes=b"NCA archive source fixture"
 def tearDown(self): self.temp.cleanup()
 def build_export(self,dest):
  od=self.archive.put_object(self.source_bytes); rd=self.archive.put_record(seal_record(make_source_record(self.source_bytes)))
  return self.archive.export_zip([rd],[od],dest),rd,od

 def test_verification_run_reservation_is_atomic_and_persistent(self):
  import threading
  barrier=threading.Barrier(2); outcomes=[]
  def reserve():
   barrier.wait()
   try: outcomes.append(("ok",self.archive.reserve_verification_run("sha256:"+"a"*64,"same-run")))
   except Exception as exc: outcomes.append(("error",str(exc)))
  threads=[threading.Thread(target=reserve) for _ in range(2)]
  [t.start() for t in threads]; [t.join() for t in threads]
  self.assertEqual(sum(x[0]=="ok" for x in outcomes),1)
  self.assertEqual(sum(x[0]=="error" for x in outcomes),1)
  with self.assertRaisesRegex(KnowledgeArchiveError,"already reserved"): self.archive.reserve_verification_run("sha256:"+"a"*64,"same-run")

 def test_verification_run_lifecycle_is_append_only_and_inspectable(self):
  plan_digest="sha256:"+"c"*64; run_id="lifecycle-run"
  self.archive.reserve_verification_run(plan_digest,run_id)
  self.assertEqual(self.archive.get_verification_run_status(plan_digest,run_id)["state"],"RESERVED")
  self.archive.append_verification_run_event(plan_digest,run_id,"RUNNING",{"started_at":"2026-12-08T03:00:00Z"})
  self.assertEqual(self.archive.get_verification_run_status(plan_digest,run_id)["state"],"RUNNING")
  self.assertEqual(self.archive.get_verification_run_status(plan_digest,run_id)["events"][0]["details"]["started_at"],"2026-12-08T03:00:00Z")
  self.archive.append_verification_run_event(plan_digest,run_id,"RECORDED",{"outcome":"INCONCLUSIVE","record_blob_digests":["sha256:"+"d"*64]})
  status=self.archive.get_verification_run_status(plan_digest,run_id)
  self.assertEqual(status["state"],"RECORDED")
  self.assertEqual(status["events"][-1]["details"]["outcome"],"INCONCLUSIVE")
  with self.assertRaisesRegex(KnowledgeArchiveError,"already exists"):
   self.archive.append_verification_run_event(plan_digest,run_id,"RECORDED",{"outcome":"REFUTES_HYPOTHESIS"})

 def test_running_reservation_is_not_reclaimed_after_interruption(self):
  plan_digest="sha256:"+"e"*64; run_id="possibly-interrupted"
  self.archive.reserve_verification_run(plan_digest,run_id)
  self.archive.append_verification_run_event(plan_digest,run_id,"RUNNING",{"started_at":"2026-12-08T03:01:00Z"})
  self.assertEqual(self.archive.get_verification_run_status(plan_digest,run_id)["state"],"RUNNING")
  with self.assertRaisesRegex(KnowledgeArchiveError,"already reserved"):
   self.archive.reserve_verification_run(plan_digest,run_id)

 def test_operator_resolution_is_append_only_and_requires_existing_completion_records(self):
  digest="sha256:"+"f"*64; run="interrupted"
  self.archive.reserve_verification_run(digest,run)
  self.archive.append_verification_run_event(digest,run,"RUNNING",{"started_at":"2026-12-08T03:10:00Z"})
  with self.assertRaisesRegex(KnowledgeArchiveError,"requires archived record digests"):
   self.archive.resolve_verification_run(digest,run,"CONFIRM_COMPLETED","operator:reviewer","checked archive")
  self.archive.put_object(b"verified recovery evidence")
  rec_digest=self.archive.put_record(seal_record(make_source_record(b"verified recovery evidence")))
  resolution_digest=self.archive.resolve_verification_run(digest,run,"CONFIRM_COMPLETED","operator:reviewer","verified all records",record_blob_digests=[rec_digest])
  status=self.archive.get_verification_run_status(digest,run)
  self.assertEqual(status["state"],"RESOLVED_COMPLETED")
  self.assertEqual(status["resolution"]["operator_id"],"operator:reviewer")
  self.assertEqual(resolution_digest,"sha256:"+hashlib.sha256((self.archive.root/"execution-runs"/"sha256"/(hashlib.sha256((digest+":"+run).encode()).hexdigest()+".resolution.json")).read_bytes()).hexdigest())
  with self.assertRaisesRegex(KnowledgeArchiveError,"already has an immutable resolution"):
   self.archive.resolve_verification_run(digest,run,"ABORT_CONFIRMED","operator:reviewer","conflicting decision")

 def test_abort_and_retry_resolution_keep_original_run_reserved(self):
  digest="sha256:"+"1"*64; run="stalled"
  self.archive.reserve_verification_run(digest,run)
  self.archive.append_verification_run_event(digest,run,"RUNNING",{"started_at":"2026-12-08T03:11:00Z"})
  with self.assertRaisesRegex(KnowledgeArchiveError,"distinct"):
   self.archive.resolve_verification_run(digest,run,"AUTHORIZE_NEW_RUN","operator:reviewer","invalid retry",new_run_id=run)
  self.archive.resolve_verification_run(digest,run,"AUTHORIZE_NEW_RUN","operator:reviewer","verified prior process stopped",new_run_id="stalled-retry-1")
  status=self.archive.get_verification_run_status(digest,run)
  self.assertEqual(status["state"],"RETRY_AUTHORIZED")
  self.assertEqual(status["resolution"]["new_run_id"],"stalled-retry-1")
  with self.assertRaisesRegex(KnowledgeArchiveError,"already reserved"):
   self.archive.reserve_verification_run(digest,run)
  self.archive.reserve_verification_run(digest,"stalled-retry-1")

 def test_abort_resolution_is_a_terminal_audit_decision(self):
  digest="sha256:"+"2"*64; run="abort-me"
  self.archive.reserve_verification_run(digest,run)
  self.archive.resolve_verification_run(digest,run,"ABORT_CONFIRMED","operator:reviewer","confirmed not started")
  self.assertEqual(self.archive.get_verification_run_status(digest,run)["state"],"RESOLVED_ABORTED")

 def test_object_put_is_deduplicated_and_verified(self):
  a=self.archive.put_object(self.source_bytes); b=self.archive.put_object(self.source_bytes); self.assertEqual(a,b); self.assertEqual(self.archive.get_object(a),self.source_bytes)
 def test_object_corruption_is_detected(self):
  d=self.archive.put_object(self.source_bytes); (self.root/"store"/"objects"/"sha256"/d.split(":")[1]).write_bytes(b"tampered")
  with self.assertRaisesRegex(KnowledgeArchiveError,"digest mismatch"): self.archive.get_object(d)
 def test_export_is_deterministic_and_verifiable(self):
  a,_,_=self.build_export(self.root/"one.zip"); b,_,_=self.build_export(self.root/"two.zip")
  self.assertEqual((self.root/"one.zip").read_bytes(),(self.root/"two.zip").read_bytes()); v=self.archive.verify_zip(self.root/"one.zip")
  self.assertTrue(v["valid"]); self.assertEqual(v["record_count"],1); self.assertEqual(v["object_count"],1); self.assertEqual(a["archive_digest"],b["archive_digest"])
 def test_export_fails_when_source_object_not_included(self):
  self.archive.put_object(self.source_bytes); rd=self.archive.put_record(seal_record(make_source_record(self.source_bytes)))
  with self.assertRaisesRegex(KnowledgeArchiveError,"missing from export"): self.archive.export_zip([rd],[],self.root/"missing.zip")
 def test_archive_byte_tampering_is_detected(self):
  self.build_export(self.root/"archive.zip"); data=bytearray((self.root/"archive.zip").read_bytes()); data[-20]^=1
  with self.assertRaises(KnowledgeArchiveError): self.archive.verify_zip(bytes(data))
 def test_duplicate_zip_member_rejected(self):
  self.build_export(self.root/"base.zip")
  with zipfile.ZipFile(self.root/"base.zip") as src: members=[(n,src.read(n)) for n in src.namelist()]
  target=self.root/"duplicate.zip"
  with warnings.catch_warnings():
   warnings.simplefilter("ignore")
   with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_STORED) as out:
    for n,d in members: out.writestr(n,d)
    out.writestr(members[-1][0],members[-1][1])
  with self.assertRaisesRegex(KnowledgeArchiveError,"duplicate ZIP member"): self.archive.verify_zip(target)
 def test_path_traversal_member_rejected(self):
  target=self.root/"bad.zip"
  with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_STORED) as out: out.writestr("export-manifest.json",b"{}"); out.writestr("../escape",b"x")
  with self.assertRaisesRegex(KnowledgeArchiveError,"unsafe archive path"): self.archive.verify_zip(target)
 def test_unreferenced_object_export_is_denied(self):
  referenced=self.archive.put_object(self.source_bytes); orphan=self.archive.put_object(b"unreferenced private object"); rd=self.archive.put_record(seal_record(make_source_record(self.source_bytes)))
  with self.assertRaisesRegex(KnowledgeArchiveError,"unreferenced objects"): self.archive.export_zip([rd],[referenced,orphan],self.root/"orphan.zip")
 def test_record_set_resolves_typed_and_digest_pinned_references(self):
  source=seal_record(make_source_record(self.source_bytes)); sr={"record_id":source["record_id"],"record_type":"source","digest":source["content_digest"]}
  evidence=generic_record("evidence:one","evidence",{"evidence_kind":"TEST","source_ref":sr,"locator":{"byte_start":0,"byte_end":1}})
  er={"record_id":evidence["record_id"],"record_type":"evidence","digest":evidence["content_digest"]}
  claim=generic_record("claim:one","claim",{"proposition":"source supports claim","claim_kind":"HYPOTHESIS","scope":"test","supporting_evidence":[er]})
  result=validate_record_set([source,evidence,claim]); self.assertEqual(result["record_count"],3); self.assertEqual(result["reference_count"],2)
 def test_record_set_rejects_dangling_reference(self):
  row=generic_record("evidence:bad","evidence",{"evidence_kind":"TEST","source_ref":{"record_id":"source:missing","record_type":"source"},"locator":{}})
  with self.assertRaisesRegex(KnowledgeArchiveError,"dangling reference"): validate_record_set([row])
 def test_record_set_rejects_reference_type_or_digest_mismatch(self):
  source=seal_record(make_source_record(self.source_bytes))
  wrong=generic_record("evidence:wrong","evidence",{"evidence_kind":"TEST","source_ref":{"record_id":source["record_id"],"record_type":"claim"},"locator":{}})
  with self.assertRaisesRegex(KnowledgeArchiveError,"reference type mismatch"): validate_record_set([source,wrong])
  bad_digest=generic_record("evidence:digest","evidence",{"evidence_kind":"TEST","source_ref":{"record_id":source["record_id"],"record_type":"source","digest":"sha256:"+"b"*64},"locator":{}})
  with self.assertRaisesRegex(KnowledgeArchiveError,"reference digest mismatch"): validate_record_set([source,bad_digest])
 def test_record_set_rejects_provenance_parent_cycles(self):
  a=generic_record("concept:a","concept",{"preferred_label":"A","language":"en"},parents=[{"record_id":"concept:b","record_type":"concept"}])
  b=generic_record("concept:b","concept",{"preferred_label":"B","language":"en"},parents=[{"record_id":"concept:a","record_type":"concept"}])
  with self.assertRaisesRegex(KnowledgeArchiveError,"provenance parent cycle"): validate_record_set([a,b])
 def test_record_set_rejects_duplicate_record_ids(self):
  a=generic_record("concept:same","concept",{"preferred_label":"A","language":"en"})
  b=generic_record("concept:same","concept",{"preferred_label":"B","language":"en"})
  with self.assertRaisesRegex(KnowledgeArchiveError,"duplicate record_id"): validate_record_set([a,b])
 def test_record_blob_corruption_is_detected(self):
  rd=self.archive.put_record(seal_record(make_source_record(self.source_bytes))); h=rd.split(":")[1]
  (self.root/"store"/"records"/"sha256"/(h+".json")).write_bytes(b"corrupt")
  with self.assertRaisesRegex(KnowledgeArchiveError,"blob digest mismatch"): self.archive.get_record(rd)
 def test_restore_rebuilds_records_and_objects_on_another_root(self):
  self.build_export(self.root/"portable.zip"); restored=KnowledgeArchive(self.root/"new-machine"); result=restored.restore_zip(self.root/"portable.zip")
  self.assertEqual(result["restored_record_count"],1); self.assertEqual(result["restored_object_count"],1); self.assertEqual(restored.get_object(result["object_digests"][0]),self.source_bytes)
  self.assertEqual(restored.get_record(result["record_blob_digests"][0])["record_id"],"source:archive-fixture")
 def test_plaintext_export_denied_for_private_record(self):
  od=self.archive.put_object(self.source_bytes); rd=self.archive.put_record(seal_record(make_source_record(self.source_bytes,"PRIVATE")))
  with self.assertRaisesRegex(KnowledgeArchiveError,"plaintext export denied"): self.archive.export_zip([rd],[od],self.root/"private.zip")
 def test_source_object_length_mismatch_denied(self):
  oversized=self.source_bytes+b"extra"; od=self.archive.put_object(oversized); row=make_source_record(oversized); row["payload"]["byte_length"]=len(self.source_bytes); rd=self.archive.put_record(seal_record(row))
  with self.assertRaisesRegex(KnowledgeArchiveError,"source object length mismatch"): self.archive.export_zip([rd],[od],self.root/"bad-length.zip")

if __name__=="__main__": unittest.main()
