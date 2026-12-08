import base64
import dataclasses
import unittest

from nca.signatures import (
    ChainAnchor,
    PublicKeyRecord,
    create_envelope,
    generate_keypair,
    verify_chain,
    verify_envelope,
)


class Ed25519EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.private, self.public = generate_keypair()
        self.record = PublicKeyRecord("publisher-A", "key-A1", self.public)

    def envelope(self, payload=None, **kwargs):
        values = {
            "private_key": self.private,
            "source_id": "publisher-A",
            "key_id": "key-A1",
            "sequence": 1,
            "issued_at": "2026-02-01",
            "payload": payload or {"fact": "Earth is a planet"},
        }
        values.update(kwargs)
        return create_envelope(**values)

    def test_public_key_only_verification(self):
        envelope = self.envelope()
        result = verify_envelope(envelope, self.record, "2026-12-01")
        self.assertEqual(result.status, "VALID")
        self.assertTrue(result.trusted_now)
        self.assertEqual(len(self.public), 32)
        self.assertEqual(len(base64.b64decode(envelope.signature_b64)), 64)

    def test_payload_tampering_is_rejected(self):
        envelope = self.envelope()
        changed = dataclasses.replace(envelope, payload_json='{"fact":"Earth is a star"}')
        self.assertEqual(verify_envelope(changed, self.record, "2026-12-01").status,
                         "INVALID_PAYLOAD")

    def test_payload_digest_tampering_is_rejected(self):
        envelope = self.envelope()
        changed = dataclasses.replace(envelope, payload_sha256="0" * 64)
        self.assertEqual(verify_envelope(changed, self.record, "2026-12-01").status,
                         "INVALID_PAYLOAD")

    def test_signature_tampering_is_rejected(self):
        envelope = self.envelope()
        changed = dataclasses.replace(envelope, signature_b64=base64.b64encode(b"0" * 64).decode())
        self.assertEqual(verify_envelope(changed, self.record, "2026-12-01").status,
                         "INVALID_SIGNATURE")

    def test_unsigned_metadata_tampering_is_rejected(self):
        envelope = self.envelope()
        changed = dataclasses.replace(envelope, sequence=2)
        self.assertEqual(verify_envelope(changed, self.record, "2026-12-01").status,
                         "INVALID_CHAIN")

    def test_unknown_public_key_is_rejected(self):
        self.assertEqual(verify_envelope(self.envelope(), None, "2026-12-01").status,
                         "UNKNOWN_KEY")

    def test_source_key_identity_mismatch_is_rejected(self):
        wrong = PublicKeyRecord("publisher-B", "key-A1", self.public)
        self.assertEqual(verify_envelope(self.envelope(), wrong, "2026-12-01").status,
                         "KEY_IDENTITY_MISMATCH")

    def test_future_evidence_is_rejected(self):
        envelope = self.envelope(issued_at="2026-12-02")
        self.assertEqual(verify_envelope(envelope, self.record, "2026-12-01").status,
                         "FUTURE_EVIDENCE")

    def test_key_not_yet_active_is_rejected(self):
        record = dataclasses.replace(self.record, active_from="2026-03-01")
        self.assertEqual(verify_envelope(self.envelope(), record, "2026-12-01").status,
                         "KEY_NOT_YET_ACTIVE")

    def test_old_key_signature_remains_historically_checkable_after_revocation(self):
        envelope = self.envelope()
        revoked = dataclasses.replace(self.record, revoked_at="2026-06-01")
        result = verify_envelope(envelope, revoked, "2026-12-01")
        self.assertEqual(result.status, "VALID_PRE_REVOCATION")
        self.assertFalse(result.trusted_now)
        self.assertIsNotNone(result.evidence_hash)

    def test_signature_created_after_revocation_is_rejected(self):
        envelope = self.envelope(issued_at="2026-07-01")
        revoked = dataclasses.replace(self.record, revoked_at="2026-06-01")
        self.assertEqual(verify_envelope(envelope, revoked, "2026-12-01").status,
                         "KEY_REVOKED")

    def test_compromised_key_withholds_current_trust(self):
        envelope = self.envelope()
        compromised = dataclasses.replace(self.record, compromised_from="2026-06-01")
        result = verify_envelope(envelope, compromised, "2026-12-01")
        self.assertEqual(result.status, "VALID_PRE_COMPROMISE")
        self.assertFalse(result.trusted_now)

    def test_signature_after_compromise_is_rejected(self):
        envelope = self.envelope(issued_at="2026-07-01")
        compromised = dataclasses.replace(self.record, compromised_from="2026-06-01")
        self.assertEqual(verify_envelope(envelope, compromised, "2026-12-01").status,
                         "KEY_COMPROMISED")

    def test_key_rotation_keeps_one_contiguous_chain(self):
        old_private, old_public = generate_keypair()
        new_private, new_public = generate_keypair()
        first = create_envelope(old_private, "publisher-A", "key-old", 1,
                                "2026-02-01", {"fact": "first"})
        second = create_envelope(new_private, "publisher-A", "key-new", 2,
                                 "2026-07-01", {"fact": "second"}, first.envelope_hash())
        registry = {
            "key-old": PublicKeyRecord("publisher-A", "key-old", old_public,
                                       revoked_at="2026-06-01"),
            "key-new": PublicKeyRecord("publisher-A", "key-new", new_public,
                                       active_from="2026-06-01"),
        }
        result = verify_chain([first, second], registry, "2026-12-01")
        self.assertEqual([item.status for item in result.results],
                         ["VALID_PRE_REVOCATION", "VALID"])
        self.assertEqual(result.anchor_status, "NOT_CHECKED")

    def test_valid_chain_matches_external_anchor(self):
        first = self.envelope({"n": 1})
        second = create_envelope(self.private, "publisher-A", "key-A1", 2,
                                 "2026-02-02", {"n": 2}, first.envelope_hash())
        anchor = ChainAnchor("publisher-A", 2, second.envelope_hash())
        result = verify_chain([first, second], {"key-A1": self.record},
                              "2026-12-01", anchor)
        self.assertEqual(result.anchor_status, "ANCHOR_MATCH")
        self.assertEqual([item.status for item in result.results], ["VALID", "VALID"])

    def test_rewritten_chain_does_not_match_retained_anchor(self):
        original = self.envelope({"fact": "original"})
        anchor = ChainAnchor("publisher-A", 1, original.envelope_hash())
        rewritten = self.envelope({"fact": "rewritten"})
        result = verify_chain([rewritten], {"key-A1": self.record},
                              "2026-12-01", anchor)
        self.assertEqual(result.results[0].status, "VALID")
        self.assertEqual(result.anchor_status, "ANCHOR_MISMATCH")

    def test_truncated_chain_does_not_match_later_anchor(self):
        first = self.envelope({"n": 1})
        second = create_envelope(self.private, "publisher-A", "key-A1", 2,
                                 "2026-02-02", {"n": 2}, first.envelope_hash())
        anchor = ChainAnchor("publisher-A", 2, second.envelope_hash())
        result = verify_chain([first], {"key-A1": self.record}, "2026-12-01", anchor)
        self.assertEqual(result.anchor_status, "ANCHOR_MISMATCH")

    def test_mixed_source_chain_is_rejected(self):
        first = self.envelope()
        other_private, _ = generate_keypair()
        second = create_envelope(other_private, "publisher-B", "key-B", 2,
                                 "2026-02-02", {"fact": "other"}, first.envelope_hash())
        result = verify_chain([first, second], {"key-A1": self.record},
                              "2026-12-01")
        self.assertEqual(result.results[-1].status, "INVALID_CHAIN")

    def test_invalid_date_and_key_length_are_rejected(self):
        with self.assertRaises(ValueError):
            PublicKeyRecord("publisher-A", "bad", b"short")
        with self.assertRaises(ValueError):
            self.envelope(issued_at="12/01/2026")


    def test_key_revocation_cannot_precede_activation(self):
        with self.assertRaisesRegex(ValueError, "cannot precede active_from"):
            PublicKeyRecord(
                "publisher-A", "key-invalid", self.public,
                active_from="2026-06-01", revoked_at="2026-05-31",
            )

    def test_key_compromise_cannot_precede_activation(self):
        with self.assertRaisesRegex(ValueError, "cannot precede active_from"):
            PublicKeyRecord(
                "publisher-A", "key-invalid", self.public,
                active_from="2026-06-01", compromised_from="2026-05-31",
            )

    def test_earliest_trust_ending_event_controls_historical_status(self):
        envelope = self.envelope(issued_at="2026-02-01")
        record = dataclasses.replace(
            self.record, revoked_at="2026-06-01", compromised_from="2026-08-01",
        )
        result = verify_envelope(envelope, record, "2026-12-01")
        self.assertEqual(result.status, "VALID_PRE_REVOCATION")
        self.assertFalse(result.trusted_now)



    def test_signature_between_revocation_and_later_compromise_is_rejected_by_revocation(self):
        envelope = self.envelope(issued_at="2026-07-01")
        record = dataclasses.replace(
            self.record, revoked_at="2026-06-01", compromised_from="2026-08-01",
        )
        result = verify_envelope(envelope, record, "2026-12-01")
        self.assertEqual(result.status, "KEY_REVOKED")
        self.assertFalse(result.trusted_now)

    def test_earlier_compromise_takes_precedence_over_later_revocation(self):
        envelope = self.envelope(issued_at="2026-02-01")
        record = dataclasses.replace(
            self.record, compromised_from="2026-06-01", revoked_at="2026-08-01",
        )
        result = verify_envelope(envelope, record, "2026-12-01")
        self.assertEqual(result.status, "VALID_PRE_COMPROMISE")
        self.assertFalse(result.trusted_now)



    def test_same_day_revocation_and_compromise_do_not_get_arbitrary_precedence(self):
        envelope = self.envelope(issued_at="2026-02-01")
        record = dataclasses.replace(
            self.record, revoked_at="2026-06-01", compromised_from="2026-06-01",
        )
        result = verify_envelope(envelope, record, "2026-12-01")
        self.assertEqual(result.status, "VALID_PRE_TRUST_TERMINATION")
        self.assertFalse(result.trusted_now)
        self.assertIn("revocation", result.reason)
        self.assertIn("compromise", result.reason)

    def test_signature_on_same_day_as_multiple_trust_endings_is_rejected_ambiguously(self):
        envelope = self.envelope(issued_at="2026-06-01")
        record = dataclasses.replace(
            self.record, revoked_at="2026-06-01", compromised_from="2026-06-01",
        )
        result = verify_envelope(envelope, record, "2026-12-01")
        self.assertEqual(result.status, "KEY_TRUST_TERMINATED")
        self.assertFalse(result.trusted_now)
        self.assertIn("revocation", result.reason)
        self.assertIn("compromise", result.reason)


    def test_registry_dates_require_canonical_yyyy_mm_dd(self):
        for field, value in (
            ("active_from", "20260601"),
            ("revoked_at", "2026-W22-1"),
            ("compromised_from", "20260601"),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    PublicKeyRecord(
                        "publisher-A", "key-invalid", self.public,
                        **{field: value},
                    )

    def test_empty_optional_trust_dates_are_not_silently_ignored(self):
        for field in ("revoked_at", "compromised_from"):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    PublicKeyRecord(
                        "publisher-A", "key-invalid", self.public,
                        **{field: ""},
                    )

    def test_envelope_issued_date_requires_canonical_yyyy_mm_dd(self):
        with self.assertRaises(ValueError):
            self.envelope(issued_at="20260601")

    def test_verification_date_requires_canonical_yyyy_mm_dd(self):
        with self.assertRaises(ValueError):
            verify_envelope(self.envelope(), self.record, "2026-W22-1")


    def test_registry_rejects_impossible_calendar_dates(self):
        for field, value in (
            ("active_from", "2026-02-30"),
            ("revoked_at", "2026-04-31"),
            ("compromised_from", "2026-13-01"),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    PublicKeyRecord(
                        "publisher-A", "key-invalid", self.public,
                        **{field: value},
                    )

    def test_date_entry_points_reject_non_string_values(self):
        with self.assertRaises(ValueError):
            PublicKeyRecord("publisher-A", "key-invalid", self.public,
                            active_from=20260601)
        with self.assertRaises(ValueError):
            create_envelope(self.private, "publisher-A", "key-A1", 1,
                            20260601, {"fact": "test"})
        with self.assertRaises(ValueError):
            verify_envelope(self.envelope(), self.record, 20261201)

    def test_leap_day_is_accepted_only_for_a_leap_year(self):
        record = PublicKeyRecord(
            "publisher-A", "key-leap", self.public,
            active_from="2024-02-29",
        )
        self.assertEqual(record.active_from, "2024-02-29")
        with self.assertRaises(ValueError):
            PublicKeyRecord(
                "publisher-A", "key-invalid", self.public,
                active_from="2025-02-29",
            )

    def test_verifier_rejects_impossible_issued_calendar_date(self):
        envelope = dataclasses.replace(self.envelope(), issued_at="2026-02-30")
        result = verify_envelope(envelope, self.record, "2026-12-01")
        self.assertEqual(result.status, "INVALID_PAYLOAD")


if __name__ == "__main__":
    unittest.main()
