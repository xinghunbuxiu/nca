import json,subprocess,tempfile,unittest
from pathlib import Path
from segmentation11_p1_witness_receipt import create_receipt,verify_receipt
from segmentation11_p1_audit_export import export
from test_segmentation11_p1_audit_export import AuditExportTests

class WitnessReceiptTests(AuditExportTests):
 def setUp(self):
  super().setUp()
  self.private=self.root/"witness-private.pem"; self.public=self.root/"witness-public.pem"
  subprocess.run(["openssl","genpkey","-algorithm","RSA","-pkeyopt","rsa_keygen_bits:2048","-out",str(self.private)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  subprocess.run(["openssl","pkey","-in",str(self.private),"-pubout","-out",str(self.public)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  export(self.run,self.store,self.archive)
  self.receipt=self.root/"witness-receipt.json"; self.signature=self.root/"witness-receipt.sig"
 def test_signed_receipt_round_trip(self):
  create_receipt(self.archive,"independent-witness-01","offline-media:case-2026-001",self.private,self.receipt,self.signature)
  result=verify_receipt(self.archive,self.receipt,self.signature,self.public)
  self.assertTrue(result["ok"]); self.assertEqual(result["custody_reference"],"offline-media:case-2026-001")
 def test_modified_receipt_rejected(self):
  create_receipt(self.archive,"independent-witness-01","vault:item-001",self.private,self.receipt,self.signature)
  data=json.loads(self.receipt.read_text()); data["witness_identity"]="forged"
  self.receipt.write_text(json.dumps(data))
  with self.assertRaisesRegex(ValueError,"canonical|signature"): verify_receipt(self.archive,self.receipt,self.signature,self.public)
 def test_archive_swap_rejected(self):
  create_receipt(self.archive,"independent-witness-01","vault:item-001",self.private,self.receipt,self.signature)
  other=self.root/"other.zip"; other.write_bytes(self.archive.read_bytes()+b"x")
  with self.assertRaises(Exception): verify_receipt(other,self.receipt,self.signature,self.public)
if __name__=="__main__": unittest.main()
