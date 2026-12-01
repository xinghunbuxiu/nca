"""Deterministic mechanism evaluation for NCA-1.5n finite trust roots."""
import json
from pathlib import Path

from nca.signatures import PublicKeyRecord, create_envelope, generate_keypair
from nca.trust_root import (
    RetainedRootHead, create_root_key_rotation, create_witness_log_anchor,
    verify_root_anchored_witness_log,
)


def main():
    root_old, old_pub = generate_keypair()
    root_new, new_pub = generate_keypair()
    witness, witness_pub = generate_keypair()
    registry = {
        "root-old": PublicKeyRecord("offline-root", "root-old", old_pub),
        "root-new": PublicKeyRecord("offline-root", "root-new", new_pub),
        "witness": PublicKeyRecord("witness-A", "witness", witness_pub),
    }
    one = create_envelope(witness, "witness-A", "witness", 1, "2026-12-01",
                          {"observation": "attestation-1"})
    two = create_envelope(witness, "witness-A", "witness", 2, "2026-12-01",
                          {"observation": "attestation-2"}, one.envelope_hash())
    anchor = create_witness_log_anchor(root_old, "offline-root", "root-old",
                                       1, "2026-12-01", [one])
    anchor_two = create_witness_log_anchor(
        root_old, "offline-root", "root-old", 2, "2026-12-01",
        [one, two], anchor.envelope_hash()
    )
    copies = [RetainedRootHead(2, anchor_two.envelope_hash())]
    anchored = verify_root_anchored_witness_log(
        [anchor, anchor_two], [one, two], registry, "root-old", "2026-12-01", copies
    )
    tail = verify_root_anchored_witness_log(
        [anchor, anchor_two], [one, two, create_envelope(
            witness, "witness-A", "witness", 3, "2026-12-01",
            {"observation": "attestation-3"}, two.envelope_hash()
        )], registry, "root-old", "2026-12-01", copies
    )
    behind = verify_root_anchored_witness_log(
        [anchor, anchor_two], [one], registry, "root-old", "2026-12-01", copies
    )
    rotation = create_root_key_rotation(
        root_old, "offline-root", "root-old", 2, "2026-12-01",
        "root-new", new_pub, 2, anchor.envelope_hash()
    )
    anchor2 = create_witness_log_anchor(
        root_new, "offline-root", "root-new", 3, "2026-12-01",
        [one, two], rotation.envelope_hash()
    )
    rotated = verify_root_anchored_witness_log(
        [anchor, rotation, anchor2], [one, two], registry,
        "root-old", "2026-12-01"
    )
    results = {
        "experiment": "NCA-1.5n",
        "cases": {
            "root_pinned_and_copy_matches": [anchored.root_log_status, anchored.witness_log_status],
            "witness_tail_after_anchor": tail.witness_log_status,
            "witness_behind_root_anchor": behind.witness_log_status,
            "authorized_root_rotation": rotated.witness_log_status,
        },
        "assertions": {
            "anchored_head_verified": anchored.root_log_status == "ROOT_LOG_HEAD_MATCHES_RETAINED_COPY" and anchored.witness_log_status == "WITNESS_LOG_ANCHORED" and anchored.root_head_matches_retained_copy,
            "tail_is_unanchored": tail.witness_log_status == "WITNESS_LOG_UNANCHORED_TAIL",
            "older_prefix_is_behind": behind.witness_log_status == "WITNESS_LOG_BEHIND_ROOT_ANCHOR",
            "successor_key_accepted_after_old_key_rotation": rotated.witness_log_status == "WITNESS_LOG_ANCHORED",
            "rollback_not_claimed": not anchored.rollback_proven and not rotated.rollback_proven,
            "independence_not_claimed": not anchored.independence_proven and not rotated.independence_proven,
        },
        "rollback_proven": False,
        "independence_proven": False,
    }
    results["passed"] = all(results["assertions"].values())
    if not results["passed"]:
        raise SystemExit("NCA-1.5n evaluation failed")
    output = Path("experiments/results/nca_1_5n_finite_trust_root.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
