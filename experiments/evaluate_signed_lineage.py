"""Deterministic adversarial evaluation of signed lineage declarations."""
import json
from pathlib import Path
from nca.lineage import EvidenceRecord
from nca.signatures import PublicKeyRecord, generate_keypair
from nca.signed_lineage import sign_lineage_record, verify_signed_lineage

def evaluate():
    ka, pa = generate_keypair()
    kb, pb = generate_keypair()
    registry = {"key-A": PublicKeyRecord("source-A", "key-A", pa),
                "key-B": PublicKeyRecord("source-B", "key-B", pb)}
    records = [EvidenceRecord("obs-A", "source-A", "claim-x", "OBSERVATION"),
               EvidenceRecord("copy-B", "source-B", "claim-x", "COPY", ("obs-A",)),
               EvidenceRecord("copy-C", "source-A", "claim-x", "COPY", ("copy-B",))]
    signed = [sign_lineage_record(ka, "key-A", records[0], "2026-12-01"),
              sign_lineage_record(kb, "key-B", records[1], "2026-12-01"),
              sign_lineage_record(ka, "key-A", records[2], "2026-12-01")]
    valid = verify_signed_lineage(signed, registry, "2026-12-01")
    tampered = list(signed)
    tampered[1] = type(signed[1])(**{**signed[1].__dict__, "payload_json":
        signed[1].payload_json.replace('"parent_ids":["obs-A"]', '"parent_ids":[]')})
    changed = verify_signed_lineage(tampered, registry, "2026-12-01")
    false_observation = sign_lineage_record(kb, "key-B",
        EvidenceRecord("claimed-new", "source-B", "claim-x", "OBSERVATION"), "2026-12-01")
    spoof = verify_signed_lineage([false_observation], registry, "2026-12-01")
    return {"experiment": "NCA-1.5i",
        "cases": [
            {"case": "signed_copy_chain", "status": valid.status,
             "records": len(valid.records), "parent_edges_preserved": valid.records[1].parent_ids == ("obs-A",)},
            {"case": "parent_link_removed_after_signing", "status": changed.status,
             "signature_statuses": list(changed.signature_statuses)},
            {"case": "self_signed_observation", "status": spoof.status,
             "observations_proven": spoof.observations_proven,
             "independence_proven": spoof.independence_proven}],
        "summary": {
            "signed_chain_valid": valid.status == "VALID_DECLARATIONS",
            "tampered_parent_link_rejected": changed.status == "UNTRUSTED_ATTESTATION",
            "self_signed_observation_not_proven": spoof.status == "VALID_DECLARATIONS"
                and not spoof.observations_proven and not spoof.independence_proven},
        "limitations": ["A signer can sign a false OBSERVATION declaration.",
            "The source identity binding in the public-key registry is trusted input.",
            "Attestations are individually signed, not replay-protected event logs.",
            "No semantic duplicate detection, trusted timestamp, or independent witness exists."]}

def main():
    result = evaluate()
    path = Path("experiments/results/nca_1_5i_signed_lineage.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not all(result["summary"].values()):
        raise SystemExit("NCA-1.5i evaluation failed")

if __name__ == "__main__": main()
