import json, tempfile, unittest
from pathlib import Path
from nca.ledger import LedgerError, append_checkpoint, append_ledger_entry, create_checkpoint, read_envelope_log, verify_ledger_with_checkpoints
from nca.signatures import PublicKeyRecord, create_envelope, generate_keypair

class PersistentLedgerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
  self.lp=self.root/"node"/"ledger.jsonl"; self.cp=self.root/"external"/"checkpoints.jsonl"
  self.writer,wp=generate_keypair(); self.witness,bp=generate_keypair()
  self.registry={"writer":PublicKeyRecord("node-A","writer",wp),"witness":PublicKeyRecord("node-B","witness",bp)}
  self.entries=[]
 def tearDown(self): self.tmp.cleanup()
 def add(self,payload):
  n=len(self.entries)+1; prev=self.entries[-1].envelope_hash() if self.entries else None
  e=create_envelope(self.writer,"node-A","writer",n,"2026-12-01",payload,prev)
  append_ledger_entry(self.lp,e,self.registry,"2026-12-01"); self.entries.append(e); return e
 def checkpoint(self):
  prev=read_envelope_log(self.cp); head=self.entries[-1]
  e=create_checkpoint(self.witness,"node-B","witness",len(prev)+1,"2026-12-01","ledger-A","node-A",len(self.entries),head.envelope_hash(),prev[-1].envelope_hash() if prev else None)
  append_checkpoint(self.cp,e,self.registry,"2026-12-01"); return e
 def verify(self):
  return verify_ledger_with_checkpoints(read_envelope_log(self.lp),read_envelope_log(self.cp),self.registry,"2026-12-01","ledger-A")
 def test_append_reload_order(self):
  self.add({"n":1}); self.add({"n":2}); self.assertEqual([e.sequence for e in read_envelope_log(self.lp)],[1,2])
 def test_duplicate_append_rejected(self):
  e=self.add({"n":1})
  with self.assertRaises(LedgerError): append_ledger_entry(self.lp,e,self.registry,"2026-12-01")
 def test_modified_existing_ledger_rejected_before_append(self):
  self.add({"n":1}); self.lp.write_text('{"bad":true}\n')
  with self.assertRaises(LedgerError): self.add({"n":2})
 def test_valid_checkpoint(self):
  self.add({"n":1}); self.add({"n":2}); self.checkpoint(); self.assertEqual(self.verify().status,"ANCHORED")
 def test_rewritten_history_detected(self):
  self.add({"x":"original"}); self.checkpoint()
  fake=create_envelope(self.writer,"node-A","writer",1,"2026-12-01",{"x":"rewritten"})
  self.lp.write_text(json.dumps(fake.to_dict(),sort_keys=True,separators=(",",":"))+"\n")
  self.assertEqual(self.verify().status,"CHECKPOINT_MISMATCH")
 def test_truncation_detected(self):
  self.add({"n":1}); self.add({"n":2}); self.checkpoint()
  self.lp.write_text(json.dumps(self.entries[0].to_dict(),sort_keys=True,separators=(",",":"))+"\n")
  self.assertEqual(self.verify().status,"CHECKPOINT_MISMATCH")
 def test_new_tail_is_explicitly_unanchored(self):
  self.add({"n":1}); self.checkpoint(); self.add({"n":2})
  r=self.verify(); self.assertEqual(r.status,"UNANCHORED_TAIL"); self.assertEqual(r.unanchored_entries,1)
 def test_wrong_ledger_checkpoint_rejected(self):
  self.add({"n":1})
  cp=create_checkpoint(self.witness,"node-B","witness",1,"2026-12-01","other","node-A",1,self.entries[0].envelope_hash())
  append_checkpoint(self.cp,cp,self.registry,"2026-12-01")
  self.assertEqual(self.verify().status,"CHECKPOINT_SCOPE_MISMATCH")
 def test_checkpoint_tampering_rejected(self):
  self.add({"n":1}); self.checkpoint(); cp=read_envelope_log(self.cp)[0]
  from dataclasses import replace
  changed=replace(cp,payload_json=cp.payload_json.replace("ledger-A","ledger-B"))
  self.cp.write_text(json.dumps(changed.to_dict(),sort_keys=True,separators=(",",":"))+"\n")
  self.assertEqual(self.verify().status,"INVALID_CHECKPOINT_CHAIN")
 def test_checkpoint_rollback_is_reported_as_unanchored_tail(self):
  self.add({"n":1}); self.checkpoint(); self.add({"n":2}); self.checkpoint()
  checkpoints=read_envelope_log(self.cp)
  self.cp.write_text(json.dumps(checkpoints[0].to_dict(),sort_keys=True,separators=(",",":"))+"\\n")
  report=self.verify()
  self.assertEqual(report.status,"UNANCHORED_TAIL")
  self.assertEqual(report.unanchored_entries,1)
 def test_malformed_or_partial_line_is_rejected(self):
  self.lp.parent.mkdir(parents=True,exist_ok=True); self.lp.write_text('{"partial":')
  with self.assertRaises(LedgerError): read_envelope_log(self.lp)
 def test_sequence_gap_is_rejected(self):
  first=self.add({"n":1})
  gap=create_envelope(self.writer,"node-A","writer",3,"2026-12-01",{"n":3},first.envelope_hash())
  with self.assertRaises(LedgerError): append_ledger_entry(self.lp,gap,self.registry,"2026-12-01")
 def test_no_checkpoint_not_assumed_trusted(self):
  self.add({"n":1}); self.assertEqual(self.verify().status,"NO_CHECKPOINT")

if __name__=="__main__": unittest.main()
