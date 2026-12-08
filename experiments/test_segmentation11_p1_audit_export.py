import json,tempfile,unittest,zipfile
from pathlib import Path
from generate_segmentation11_p1_fixtures import build as fixtures
from segmentation11_p1_package import build
from segmentation11_p1_run_lifecycle import initialize_run,freeze_run
from segmentation11_p1_intake import accept
from segmentation11_p1_audit_export import export,verify
class AuditExportTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.store=self.root/"intake"; self.store.mkdir()
  self.package,self.key=build(fixtures()); self.run=initialize_run("audit-run",self.package["package_sha256"],self.root/"runs")
  sub={"schema_version":"NCA-SEG11-P1-SUBMISSION-02","submission_id":"candidate-a","task_package_sha256":self.package["package_sha256"],"responses":[{"task_id":t["task_id"],"spans":[]} for t in self.package["tasks"]]}
  accept(self.package,json.dumps(sub).encode(),self.store,self.run); freeze_run("audit-run",self.package["package_sha256"],self.store,self.root/"runs"); self.archive=self.root/"audit.zip"
 def tearDown(self): self.tmp.cleanup()
 def test_export_verify(self):
  export(self.run,self.store,self.archive); self.assertTrue(verify(self.archive)["ok"])
  with zipfile.ZipFile(self.archive) as z: self.assertNotIn("answer-key.json",z.namelist()); self.assertIn("intake/candidate-a/submission.json",z.namelist())
 def test_tamper_fails(self):
  export(self.run,self.store,self.archive)
  with zipfile.ZipFile(self.archive) as z: items={n:z.read(n) for n in z.namelist()}
  items["intake/candidate-a/submission.json"]+=b" "
  with zipfile.ZipFile(self.archive,"w") as z:
   for n,b in items.items(): z.writestr(n,b)
  with self.assertRaisesRegex(ValueError,"inventory digest"): verify(self.archive)
 def test_duplicate_name_fails(self):
  export(self.run,self.store,self.archive)
  with zipfile.ZipFile(self.archive,"a") as z: z.writestr("events.jsonl",b"")
  with self.assertRaisesRegex(ValueError,"duplicate ZIP"): verify(self.archive)
 def test_traversal_fails(self):
  with zipfile.ZipFile(self.archive,"w") as z: z.writestr("../escape",b"x")
  with self.assertRaisesRegex(ValueError,"unsafe ZIP"): verify(self.archive)

 def test_export_is_exclusive_and_fsyncs_archive_and_parent(self):
  from unittest.mock import patch
  import segmentation11_p1_audit_export as module
  files=[]; directories=[]
  real_file=module._fsync_file; real_directory=module._fsync_directory
  def track_file(path):
   files.append(Path(path)); return real_file(path)
  def track_directory(path):
   directories.append(Path(path)); return real_directory(path)
  with patch.object(module,"_fsync_file",side_effect=track_file), patch.object(module,"_fsync_directory",side_effect=track_directory):
   export(self.run,self.store,self.archive)
  self.assertIn(self.archive,files)
  self.assertIn(self.root,directories)
  with self.assertRaises(FileExistsError): export(self.run,self.store,self.archive)

 def test_export_fsync_failure_preserves_archive_without_overwrite(self):
  from unittest.mock import patch
  import segmentation11_p1_audit_export as module
  with patch.object(module,"_fsync_file",side_effect=OSError("injected archive fsync failure")):
   with self.assertRaisesRegex(OSError,"archive fsync failure"): export(self.run,self.store,self.archive)
  self.assertTrue(self.archive.is_file())
  with self.assertRaises(FileExistsError): export(self.run,self.store,self.archive)

if __name__=="__main__": unittest.main()
