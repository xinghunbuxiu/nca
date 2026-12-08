import json,subprocess,tempfile,unittest,zipfile
from pathlib import Path
from generate_segmentation11_p1_fixtures import build as fixtures
from segmentation11_p1_package import build
from segmentation11_p1_run_lifecycle import initialize_run,freeze_run
from segmentation11_p1_intake import accept
from segmentation11_p1_audit_export import export,verify as exporter_verify
import segmentation11_p1_witness_receipt as witness_module
from segmentation11_p1_witness_receipt import create_receipt,verify_receipt,verify_witness_archive,verifier_source_sha256

class WitnessReceiptTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.store=self.root/"intake"; self.store.mkdir()
  package,key=build(fixtures()); self.run=initialize_run("witness-run",package["package_sha256"],self.root/"runs")
  submission={"schema_version":"NCA-SEG11-P1-SUBMISSION-02","submission_id":"candidate-a","task_package_sha256":package["package_sha256"],"responses":[{"task_id":t["task_id"],"spans":[]} for t in package["tasks"]]}
  accept(package,json.dumps(submission).encode(),self.store,self.run); freeze_run("witness-run",package["package_sha256"],self.store,self.root/"runs")
  self.archive=self.root/"audit.zip"; export(self.run,self.store,self.archive)
  self.private=self.root/"witness-private.pem"; self.public=self.root/"witness-public.pem"
  subprocess.run(["openssl","genpkey","-algorithm","RSA","-pkeyopt","rsa_keygen_bits:2048","-out",str(self.private)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  subprocess.run(["openssl","pkey","-in",str(self.private),"-pubout","-out",str(self.public)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  self.receipt=self.root/"witness-receipt.json"; self.signature=self.root/"witness-receipt.sig"
 def tearDown(self): self.tmp.cleanup()
 def sign(self):
  return create_receipt(self.archive,"independent-witness-01","offline-vault:case-001",self.private,self.receipt,self.signature)
 def test_independent_witness_verifier_cross_checks_exporter(self):
  independent=verify_witness_archive(self.archive); exporter=exporter_verify(self.archive)
  self.assertEqual(independent["archive_sha256"],exporter["archive_sha256"])
  with zipfile.ZipFile(self.archive) as z: self.assertEqual(independent["manifest_sha256"],json.loads(z.read("frozen-manifest.json"))["manifest_sha256"])
  self.assertEqual(independent["event_chain_head"],exporter["event_chain_head"])
 def test_independent_verifier_rejects_unmanifested_semantic_path(self):
  import hashlib,zipfile
  with zipfile.ZipFile(self.archive) as z: entries={n:z.read(n) for n in z.namelist()}
  inventory=json.loads(entries["audit-inventory.json"])
  extra=b"unexpected"
  entries["unexpected.txt"]=extra
  inventory["entries"].append({"path":"unexpected.txt","byte_length":len(extra),"sha256":hashlib.sha256(extra).hexdigest()})
  entries["audit-inventory.json"]=json.dumps(inventory,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()+b"\n"
  changed=self.root/"extra-entry.zip"
  with zipfile.ZipFile(changed,"w") as z:
   for name,data in entries.items(): z.writestr(name,data)
  with self.assertRaisesRegex(ValueError,"unexpected or unmanifested"): verify_witness_archive(changed)
 def test_signed_receipt_round_trip(self):
  self.sign(); result=verify_receipt(self.archive,self.receipt,self.signature,self.public)
  self.assertTrue(result["ok"]); self.assertEqual(result["custody_reference"],"offline-vault:case-001"); self.assertEqual(result["witness_verifier_source_sha256"],verifier_source_sha256())
 def test_historical_verifier_digest_does_not_block_later_verification(self):
  self.sign(); recorded=verifier_source_sha256(); original=witness_module.verifier_source_sha256
  witness_module.verifier_source_sha256=lambda:"f"*64
  try:
   result=verify_receipt(self.archive,self.receipt,self.signature,self.public)
  finally:
   witness_module.verifier_source_sha256=original
  self.assertTrue(result["ok"]); self.assertEqual(result["witness_verifier_source_sha256"],recorded)
  self.assertFalse(result["verifier_source_matches"])
 def test_modified_receipt_rejected(self):
  self.sign(); data=json.loads(self.receipt.read_text()); data["witness_identity"]="forged"
  self.receipt.write_text(json.dumps(data))
  with self.assertRaisesRegex(ValueError,"canonical|signature"): verify_receipt(self.archive,self.receipt,self.signature,self.public)
 def test_signature_mutation_rejected(self):
  self.sign(); self.signature.write_bytes(self.signature.read_bytes()+b"x")
  with self.assertRaisesRegex(ValueError,"signature (verification failed|length does not match)"):
   verify_receipt(self.archive,self.receipt,self.signature,self.public)
 def test_archive_swap_rejected(self):
  self.sign(); other=self.root/"other.zip"; other.write_bytes(self.archive.read_bytes()+b"x")
  with self.assertRaisesRegex(ValueError,"binding mismatch: archive_sha256"): verify_receipt(other,self.receipt,self.signature,self.public)
 def test_same_output_path_rejected(self):
  with self.assertRaisesRegex(ValueError,"distinct output paths"):
   create_receipt(self.archive,"witness","vault:item",self.private,self.receipt,self.receipt)
 def test_symlink_output_rejected_without_target_mutation(self):
  target=self.root/"protected.txt"; target.write_text("keep")
  link=self.root/"receipt-link.json"; link.symlink_to(target)
  with self.assertRaises(FileExistsError):
   create_receipt(self.archive,"witness","vault:item",self.private,link,self.signature)
  self.assertEqual(target.read_text(),"keep")
 def test_wrong_public_key_rejected(self):
  self.sign(); other_private=self.root/"other-private.pem"; other_public=self.root/"other-public.pem"
  subprocess.run(["openssl","genpkey","-algorithm","RSA","-pkeyopt","rsa_keygen_bits:2048","-out",str(other_private)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  subprocess.run(["openssl","pkey","-in",str(other_private),"-pubout","-out",str(other_public)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  with self.assertRaisesRegex(ValueError,"fingerprint mismatch"): verify_receipt(self.archive,self.receipt,self.signature,other_public)

 def test_receipt_creation_fsyncs_both_artifacts_and_directories(self):
  from unittest.mock import patch
  files=[]; directories=[]
  real_file=witness_module._fsync_file; real_directory=witness_module._fsync_directory
  def track_file(path):
   files.append(Path(path)); return real_file(path)
  def track_directory(path):
   directories.append(Path(path)); return real_directory(path)
  with patch.object(witness_module,"_fsync_file",side_effect=track_file), patch.object(witness_module,"_fsync_directory",side_effect=track_directory):
   self.sign()
  self.assertIn(self.receipt,files); self.assertIn(self.signature,files)
  self.assertIn(self.root,directories)

 def test_signature_fsync_failure_preserves_receipt_and_signature(self):
  from unittest.mock import patch
  real_file=witness_module._fsync_file
  def fail_signature(path):
   if Path(path)==self.signature: raise OSError("injected signature fsync failure")
   return real_file(path)
  with patch.object(witness_module,"_fsync_file",side_effect=fail_signature):
   with self.assertRaisesRegex(OSError,"signature fsync failure"):
    self.sign()
  self.assertTrue(self.receipt.is_file())
  self.assertTrue(self.signature.is_file())
  with self.assertRaises(FileExistsError):
   self.sign()


 def test_private_key_with_group_or_other_permissions_is_rejected(self):
  self.private.chmod(0o644)
  try:
   with self.assertRaisesRegex(ValueError,"permissions must deny group and other"):
    self.sign()
  finally:
   self.private.chmod(0o600)

if __name__=="__main__": unittest.main()
