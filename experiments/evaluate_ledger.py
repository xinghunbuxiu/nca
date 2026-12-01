"""Deterministic NCA-1.5k ledger/checkpoint evaluation."""
import json,tempfile
from pathlib import Path
from nca.ledger import append_checkpoint,append_ledger_entry,create_checkpoint,read_envelope_log,verify_ledger_with_checkpoints
from nca.signatures import PublicKeyRecord,create_envelope,generate_keypair

def evaluate():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp); lp=root/"node-a"/"ledger.jsonl"; cp=root/"external-witness"/"checkpoints.jsonl"
  writer,wp=generate_keypair(); witness,bp=generate_keypair()
  registry={"writer":PublicKeyRecord("node-A","writer",wp),"witness":PublicKeyRecord("node-B","witness",bp)}
  first=create_envelope(writer,"node-A","writer",1,"2026-12-01",{"event":"one"})
  append_ledger_entry(lp,first,registry,"2026-12-01")
  checkpoint=create_checkpoint(witness,"node-B","witness",1,"2026-12-01","nca-demo-ledger","node-A",1,first.envelope_hash())
  append_checkpoint(cp,checkpoint,registry,"2026-12-01")
  anchored=verify_ledger_with_checkpoints(read_envelope_log(lp),read_envelope_log(cp),registry,"2026-12-01","nca-demo-ledger")
  second=create_envelope(writer,"node-A","writer",2,"2026-12-01",{"event":"two"},first.envelope_hash())
  append_ledger_entry(lp,second,registry,"2026-12-01")
  tail=verify_ledger_with_checkpoints(read_envelope_log(lp),read_envelope_log(cp),registry,"2026-12-01","nca-demo-ledger")
  forged=create_envelope(writer,"node-A","writer",1,"2026-12-01",{"event":"rewritten"})
  tp=root/"rewritten.jsonl"; tp.write_text(json.dumps(forged.to_dict(),sort_keys=True,separators=(",",":"))+"\n")
  rewritten=verify_ledger_with_checkpoints(read_envelope_log(tp),read_envelope_log(cp),registry,"2026-12-01","nca-demo-ledger")
  return {"milestone":"NCA-1.5k","cases":[
   {"case":"external_checkpoint","status":anchored.status},
   {"case":"append_after_checkpoint","status":tail.status,"anchored_sequence":tail.anchored_sequence,"unanchored_entries":tail.unanchored_entries},
   {"case":"rewritten_history","status":rewritten.status}],
   "summary":{"checkpoint_match":anchored.status=="ANCHORED","unanchored_tail_explicit":tail.status=="UNANCHORED_TAIL" and tail.unanchored_entries==1,"rewritten_history_detected":rewritten.status=="CHECKPOINT_MISMATCH"},
   "limitations":["checkpoint store must be retained and authenticated independently","single writer per ledger file; no consensus or replication","entries after latest checkpoint remain unanchored","signatures do not prove observation or claim truth","no trusted timestamp, secure key custody, or FactMemory integration"]}

def main():
 result=evaluate(); print(json.dumps(result,ensure_ascii=False,indent=2))
 Path("experiments/results").mkdir(parents=True,exist_ok=True)
 Path("experiments/results/nca_1_5k_ledger.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 if not all(result["summary"].values()): raise SystemExit("ledger evaluation failed")
if __name__=="__main__": main()
