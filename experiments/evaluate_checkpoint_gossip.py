"""Small deterministic adversarial evaluation for NCA-1.5l."""
import json
from pathlib import Path
from nca.checkpoint_gossip import create_checkpoint_receipt, verify_checkpoint_gossip
from nca.ledger import create_checkpoint
from nca.signatures import PublicKeyRecord, generate_keypair


def main():
    writer, wp = generate_keypair()
    authority, ap = generate_keypair()
    a_key, a_pub = generate_keypair()
    b_key, b_pub = generate_keypair()
    registry = {
        "writer": PublicKeyRecord("ledger-writer", "writer", wp),
        "authority": PublicKeyRecord("checkpoint-authority", "authority", ap),
        "a": PublicKeyRecord("node-a", "a", a_pub),
        "b": PublicKeyRecord("node-b", "b", b_pub),
    }
    def checkpoint(seq, head):
        return create_checkpoint(authority, "checkpoint-authority", "authority", seq,
            "2026-12-01", "ledger-demo", "ledger-writer", seq, head,
            None if seq == 1 else "previous-checkpoint")
    def receipt(key, source, seq, cp, previous=None):
        return create_checkpoint_receipt(key, source, source[-1], seq, "2026-12-01", cp, previous)
    same = checkpoint(5, "same-head")
    consistent = verify_checkpoint_gossip({
        "node-a": [receipt(a_key, "node-a", 1, same)],
        "node-b": [receipt(b_key, "node-b", 1, same)],
    }, registry, "2026-12-01", {"node-a", "node-b"})
    split = verify_checkpoint_gossip({
        "node-a": [receipt(a_key, "node-a", 1, checkpoint(5, "head-a"))],
        "node-b": [receipt(b_key, "node-b", 1, checkpoint(5, "head-b"))],
    }, registry, "2026-12-01")
    stale = verify_checkpoint_gossip({
        "node-a": [receipt(a_key, "node-a", 1, checkpoint(8, "head-8"))],
        "node-b": [receipt(b_key, "node-b", 1, checkpoint(6, "head-6"))],
    }, registry, "2026-12-01")
    results = {
        "experiment": "NCA-1.5l",
        "cases": {
            "matching_views": consistent.status,
            "same_sequence_split_view": split.status,
            "older_peer_view": stale.status,
        },
        "assertions": {
            "matching_views_consistent": consistent.status == "CONSISTENT",
            "split_view_detected": split.status == "EQUIVOCATION",
            "older_view_not_called_proven_rollback": stale.status == "STALE_OR_BEHIND" and not stale.rollback_proven,
        },
        "rollback_proven": False,
        "independence_proven": False,
    }
    results["passed"] = all(results["assertions"].values())
    if not results["passed"]:
        raise SystemExit("NCA-1.5l evaluation failed")
    path = Path("experiments/results/nca_1_5l_checkpoint_gossip.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
