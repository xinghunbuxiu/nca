"""Deterministic NCA-1.5j collection-witness evaluation."""
import json
from pathlib import Path
from nca.lineage import EvidenceRecord
from nca.signatures import PublicKeyRecord, generate_keypair
from nca.signed_lineage import sign_lineage_record, verify_signed_lineage
from nca.witness import CollectionEvent, sign_collection_event, verify_collection_events

def evaluate():
    private, registry = {}, {}
    for source in ("collector", "witness"):
        private[source], pub = generate_keypair()
        registry["key-"+source] = PublicKeyRecord(source, "key-"+source, pub)
    rec = EvidenceRecord("obs-1","collector","claim-1","OBSERVATION")
    signed = sign_lineage_record(private["collector"],"key-collector",rec,"2026-12-01")
    lineage = verify_signed_lineage([signed],registry,"2026-12-01")
    event = CollectionEvent("event-1","obs-1","claim-1","collector","witness",
                            "2026-12-01","nonce-1","manual-inspection")
    c = sign_collection_event(private["collector"],"key-collector",event,"COLLECTOR","2026-12-01")
    w = sign_collection_event(private["witness"],"key-witness",event,"WITNESS","2026-12-01")
    valid = verify_collection_events([c,w],registry,"2026-12-01",lineage)
    missing = verify_collection_events([c],registry,"2026-12-01",lineage)
    replay = verify_collection_events([c,w,c,w],registry,"2026-12-01",lineage)
    return {"experiment":"NCA-1.5j","cases":[
        {"case":"dual_signed_event","status":valid.status,"count":valid.witnessed_event_count},
        {"case":"missing_witness","status":missing.status},
        {"case":"replayed_pair","status":replay.status}],
        "summary":{"dual_signature_accepted":valid.status=="WITNESSED_COLLECTION_EVENTS",
                   "missing_witness_rejected":missing.status=="INCOMPLETE_WITNESS_PAIR",
                   "replay_rejected":replay.status=="DUPLICATE_OR_MISSING_ROLE",
                   "observation_not_proven":not valid.observations_proven,
                   "truth_not_proven":not valid.claim_truth_proven,
                   "independence_not_proven":not valid.independence_proven},
        "limitations":["signers may collude","source identity depends on trusted key registry",
                       "replay detection is limited to one supplied batch",
                       "observed_at is signed metadata, not a trusted timestamp",
                       "no sensor attestation, external timestamp, or transparency log"]}
def main():
    result=evaluate()
    path=Path("experiments/results/nca_1_5j_witness.json")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not all(result["summary"].values()): raise SystemExit("evaluation failed")
if __name__=="__main__": main()
