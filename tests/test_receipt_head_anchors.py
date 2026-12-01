import unittest
from nca.receipt_head_anchors import (
    create_retainer_head_attestation, verify_retainer_receipt_head,
)
from nca.checkpoint_gossip import create_checkpoint_receipt
from nca.ledger import create_checkpoint
from nca.signatures import PublicKeyRecord, generate_keypair


class ReceiptHeadAnchorTests(unittest.TestCase):
    def setUp(self):
        self.writer, wp = generate_keypair()
        self.authority, ap = generate_keypair()
        self.retainer, rp = generate_keypair()
        self.other_retainer, orp = generate_keypair()
        self.witness_a, wa = generate_keypair()
        self.witness_b, wb = generate_keypair()
        self.registry = {
            "writer": PublicKeyRecord("ledger-writer", "writer", wp),
            "authority": PublicKeyRecord("checkpoint-authority", "authority", ap),
            "retainer": PublicKeyRecord("node-retainer", "retainer", rp),
            "other-retainer": PublicKeyRecord("other-retainer", "other-retainer", orp),
            "witness-a": PublicKeyRecord("witness-a", "witness-a", wa),
            "witness-b": PublicKeyRecord("witness-b", "witness-b", wb),
        }

    def checkpoint(self, seq, head):
        return create_checkpoint(self.authority, "checkpoint-authority", "authority",
            seq, "2026-12-01", "ledger-1", "ledger-writer", seq, head,
            None if seq == 1 else "checkpoint-prev")

    def receipt(self, seq, cp, previous=None):
        return create_checkpoint_receipt(self.retainer, "node-retainer", "retainer",
            seq, "2026-12-01", cp, previous)

    def other_receipt(self):
        cp = self.checkpoint(4, "other-head")
        return create_checkpoint_receipt(self.other_retainer, "other-retainer", "other-retainer",
            1, "2026-12-01", cp)

    def attest(self, key, source, seq, receipt, previous=None):
        return create_retainer_head_attestation(key, source, source, seq,
            "2026-12-01", receipt, previous)

    def chain_two(self):
        one = self.receipt(1, self.checkpoint(5, "head-5"))
        two = self.receipt(2, self.checkpoint(6, "head-6"), one.envelope_hash())
        return one, two

    def test_presented_head_matches_independent_anchor(self):
        one, two = self.chain_two()
        att = self.attest(self.witness_a, "witness-a", 1, two)
        report = verify_retainer_receipt_head([one, two], {"witness-a": [att]},
            self.registry, "2026-12-01", {"witness-a"})
        self.assertEqual(report.status, "MATCHES_ATTESTED_HEAD")
        self.assertFalse(report.rollback_proven)
        self.assertFalse(report.independence_proven)

    def test_valid_old_prefix_is_behind_previously_attested_head(self):
        one, two = self.chain_two()
        att = self.attest(self.witness_a, "witness-a", 1, two)
        report = verify_retainer_receipt_head([one], {"witness-a": [att]},
            self.registry, "2026-12-01", {"witness-a"})
        self.assertEqual(report.status, "BEHIND_PREVIOUSLY_ATTESTED_HEAD")
        self.assertFalse(report.rollback_proven)

    def test_newer_head_is_unanchored_until_peer_retains_it(self):
        one, two = self.chain_two()
        three = self.receipt(3, self.checkpoint(7, "head-7"), two.envelope_hash())
        att = self.attest(self.witness_a, "witness-a", 1, two)
        report = verify_retainer_receipt_head([one, two, three], {"witness-a": [att]},
            self.registry, "2026-12-01")
        self.assertEqual(report.status, "UNANCHORED_NEW_HEAD")

    def test_same_sequence_different_valid_receipt_is_retainer_equivocation(self):
        one = self.receipt(1, self.checkpoint(5, "head-5"))
        anchored = self.receipt(2, self.checkpoint(6, "head-A"), one.envelope_hash())
        presented = self.receipt(2, self.checkpoint(6, "head-B"), one.envelope_hash())
        att = self.attest(self.witness_a, "witness-a", 1, anchored)
        report = verify_retainer_receipt_head([one, presented], {"witness-a": [att]},
            self.registry, "2026-12-01")
        self.assertEqual(report.status, "RETAINER_EQUIVOCATION")

    def test_two_witnesses_reveal_two_signed_heads_at_same_sequence(self):
        one = self.receipt(1, self.checkpoint(5, "head-5"))
        a = self.receipt(2, self.checkpoint(6, "head-A"), one.envelope_hash())
        b = self.receipt(2, self.checkpoint(6, "head-B"), one.envelope_hash())
        att_a = self.attest(self.witness_a, "witness-a", 1, a)
        att_b = self.attest(self.witness_b, "witness-b", 1, b)
        report = verify_retainer_receipt_head([one, a],
            {"witness-a": [att_a], "witness-b": [att_b]}, self.registry, "2026-12-01")
        self.assertEqual(report.status, "RETAINER_EQUIVOCATION")

    def test_witness_signed_view_regression_is_detected(self):
        one, two = self.chain_two()
        att1 = self.attest(self.witness_a, "witness-a", 1, two)
        att2 = self.attest(self.witness_a, "witness-a", 2, one, att1.envelope_hash())
        report = verify_retainer_receipt_head([one, two], {"witness-a": [att1, att2]},
            self.registry, "2026-12-01")
        self.assertEqual(report.status, "WITNESS_VIEW_REGRESSION")

    def test_missing_configured_witness_is_not_attack(self):
        one, two = self.chain_two()
        att = self.attest(self.witness_a, "witness-a", 1, two)
        report = verify_retainer_receipt_head([one, two], {"witness-a": [att]},
            self.registry, "2026-12-01", {"witness-a", "witness-b"})
        self.assertEqual(report.status, "INCOMPLETE_WITNESSES")

    def test_tampered_witness_attestation_is_rejected(self):
        from dataclasses import replace
        one, two = self.chain_two()
        att = self.attest(self.witness_a, "witness-a", 1, two)
        tampered = replace(att, payload_json=att.payload_json.replace("head-6", "head-X"))
        report = verify_retainer_receipt_head([one, two], {"witness-a": [tampered]},
            self.registry, "2026-12-01")
        self.assertEqual(report.status, "INVALID_WITNESS_CHAIN")

    def test_witness_chain_can_cover_multiple_retainers(self):
        one, two = self.chain_two()
        other = self.other_receipt()
        other_att = self.attest(self.witness_a, "witness-a", 1, other)
        target_att = self.attest(self.witness_a, "witness-a", 2, two, other_att.envelope_hash())
        report = verify_retainer_receipt_head([one, two], {"witness-a": [other_att, target_att]},
            self.registry, "2026-12-01", {"witness-a"})
        self.assertEqual(report.status, "MATCHES_ATTESTED_HEAD")

    def test_no_external_anchor_is_explicit(self):
        one, two = self.chain_two()
        report = verify_retainer_receipt_head([one, two], {}, self.registry, "2026-12-01")
        self.assertEqual(report.status, "NO_EXTERNAL_HEAD_ANCHOR")


if __name__ == "__main__":
    unittest.main()
