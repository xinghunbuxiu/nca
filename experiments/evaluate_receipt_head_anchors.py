"""Deterministic evaluation of independently anchored retainer receipt heads."""
import json
from pathlib import Path
from nca.receipt_head_anchors import create_retainer_head_attestation, verify_retainer_receipt_head
from nca.checkpoint_gossip import create_checkpoint_receipt
from nca.ledger import create_checkpoint
from nca.signatures import PublicKeyRecord, generate_keypair


def main():
    _, writer_pub = generate_keypair()
    authority, authority_pub = generate_keypair()
    retainer, retainer_pub = generate_keypair()
    witness, witness_pub = generate_keypair()
    registry = {
        "writer": PublicKeyRecord("ledger-writer", "writer", writer_pub),
        "authority": PublicKeyRecord("checkpoint-authority", "authority", authority_pub),
        "retainer": PublicKeyRecord("node-retainer", "retainer", retainer_pub),
        "witness": PublicKeyRecord("witness", "witness", witness_pub),
    }
    def cp(seq):
        return create_checkpoint(authority, "checkpoint-authority", "authority", seq,
            "2026-12-01", "ledger-demo", "ledger-writer", seq, f"head-{seq}",
            None if seq == 1 else "previous-checkpoint")
    def receipt(seq, previous=None):
        return create_checkpoint_receipt(retainer, "node-retainer", "retainer",
            seq, "2026-12-01", cp(seq + 4), previous)
    one = receipt(1)
    two = receipt(2, one.envelope_hash())
    three = receipt(3, two.envelope_hash())
    anchor = create_retainer_head_attestation(witness, "witness", "witness", 1,
        "2026-12-01", two)
    match = verify_retainer_receipt_head([one, two], {"witness": [anchor]}, registry, "2026-12-01")
    behind = verify_retainer_receipt_head([one], {"witness": [anchor]}, registry, "2026-12-01")
    newer = verify_retainer_receipt_head([one, two, three], {"witness": [anchor]}, registry, "2026-12-01")
    results = {
        "experiment": "NCA-1.5m",
        "cases": {
            "presented_head_matches_anchor": match.status,
            "valid_prefix_behind_anchor": behind.status,
            "newer_head_waits_for_anchor": newer.status,
        },
        "assertions": {
            "match_detected": match.status == "MATCHES_ATTESTED_HEAD",
            "behind_not_called_proven_rollback": behind.status == "BEHIND_PREVIOUSLY_ATTESTED_HEAD" and not behind.rollback_proven,
            "new_head_unanchored": newer.status == "UNANCHORED_NEW_HEAD",
        },
        "rollback_proven": False,
        "independence_proven": False,
    }
    results["passed"] = all(results["assertions"].values())
    if not results["passed"]:
        raise SystemExit("NCA-1.5m evaluation failed")
    path = Path("experiments/results/nca_1_5m_receipt_head_anchors.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
