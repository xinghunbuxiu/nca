"""Deterministic public-key signature and external-anchor mechanism evaluation."""
import json

from nca.signatures import (
    ChainAnchor,
    PublicKeyRecord,
    create_envelope,
    generate_keypair,
    verify_chain,
    verify_envelope,
)


def evaluate():
    old_private, old_public = generate_keypair()
    new_private, new_public = generate_keypair()
    old_record = PublicKeyRecord("publisher-A", "old-key", old_public,
                                 revoked_at="2026-06-01")
    new_record = PublicKeyRecord("publisher-A", "new-key", new_public,
                                 active_from="2026-06-01")
    valid = create_envelope(old_private, "publisher-A", "old-key", 1,
                            "2026-02-01", {"fact": "Earth is a planet"})
    second = create_envelope(new_private, "publisher-A", "new-key", 2,
                             "2026-07-01", {"fact": "Moon orbits Earth"},
                             valid.envelope_hash())
    anchor = ChainAnchor("publisher-A", 2, second.envelope_hash())
    rewritten = create_envelope(old_private, "publisher-A", "old-key", 1,
                                "2026-02-01", {"fact": "Earth is a star"})
    tampered = type(valid)(**{**valid.to_dict(), "payload_json": '{"fact":"tampered"}'})
    registry = {"old-key": old_record, "new-key": new_record}

    checks = [
        ("public_key_verification", verify_envelope(
            valid, PublicKeyRecord("publisher-A", "old-key", old_public), "2026-03-01").status,
         "VALID"),
        ("payload_tamper", verify_envelope(tampered, old_record, "2026-03-01").status,
         "INVALID_PAYLOAD"),
        ("unknown_key", verify_envelope(valid, None, "2026-03-01").status,
         "UNKNOWN_KEY"),
        ("wrong_publisher", verify_envelope(
            valid, PublicKeyRecord("publisher-B", "old-key", old_public), "2026-03-01").status,
         "KEY_IDENTITY_MISMATCH"),
        ("historical_after_revocation", verify_envelope(valid, old_record, "2026-12-01").status,
         "VALID_PRE_REVOCATION"),
        ("new_key_after_rotation", verify_envelope(second, new_record, "2026-12-01",
                                                    2, valid.envelope_hash()).status,
         "VALID"),
        ("old_key_after_revocation", verify_envelope(
            create_envelope(old_private, "publisher-A", "old-key", 1, "2026-07-01", {"x": 1}),
            old_record, "2026-12-01").status, "KEY_REVOKED"),
        ("valid_rotated_chain", verify_chain([valid, second], registry,
                                              "2026-12-01", anchor).anchor_status,
         "ANCHOR_MATCH"),
        ("rewritten_history_anchor", verify_chain([rewritten], registry,
                                                   "2026-12-01",
                                                   ChainAnchor("publisher-A", 1,
                                                               valid.envelope_hash())).anchor_status,
         "ANCHOR_MISMATCH"),
        ("truncated_history_anchor", verify_chain([valid], registry,
                                                   "2026-12-01", anchor).anchor_status,
         "ANCHOR_MISMATCH"),
        ("future_evidence", verify_envelope(
            create_envelope(old_private, "publisher-A", "old-key", 1, "2026-12-02", {"x": 1}),
            PublicKeyRecord("publisher-A", "old-key", old_public), "2026-12-01").status,
         "FUTURE_EVIDENCE"),
        ("wrong_chain_link", verify_chain(
            [valid, type(second)(**{**second.to_dict(), "previous_hash": "f" * 64})],
            registry, "2026-12-01").results[-1].status, "INVALID_CHAIN"),
    ]
    details = [
        {"case": name, "actual": actual, "expected": expected, "passed": actual == expected}
        for name, actual, expected in checks
    ]
    return {
        "milestone": "NCA-1.5g",
        "mechanism_cases": len(details),
        "passed": sum(item["passed"] for item in details),
        "failed": sum(not item["passed"] for item in details),
        "all_passed": all(item["passed"] for item in details),
        "details": details,
        "limitations": [
            "Ed25519 verifies control of a private key, not the truth of a claim.",
            "Public-key trust and key ownership binding require an independently trusted registry.",
            "Revocation and compromise dates are caller-supplied; there is no trusted timestamp authority.",
            "A chain anchor only prevents undetected rewriting if retained independently and authenticated.",
            "The module does not securely store, provision, back up, or recover private keys.",
        ],
    }


def main():
    result = evaluate()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
