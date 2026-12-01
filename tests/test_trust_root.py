import unittest
from dataclasses import replace

from nca.signatures import PublicKeyRecord, create_envelope, generate_keypair
from nca.trust_root import (
    RetainedRootHead, create_root_key_rotation, create_witness_log_anchor,
    verify_root_anchored_witness_log,
)


class FiniteTrustRootTests(unittest.TestCase):
    def setUp(self):
        self.root_old, old_pub = generate_keypair()
        self.root_new, new_pub = generate_keypair()
        self.witness, witness_pub = generate_keypair()
        self.other_witness, other_pub = generate_keypair()
        self.registry = {
            "root-old": PublicKeyRecord("offline-root", "root-old", old_pub),
            "root-new": PublicKeyRecord("offline-root", "root-new", new_pub),
            "witness": PublicKeyRecord("witness-A", "witness", witness_pub),
            "other-witness": PublicKeyRecord("witness-B", "other-witness", other_pub),
        }
        self.w1 = create_envelope(self.witness, "witness-A", "witness", 1,
                                  "2026-12-01", {"event": "receipt-head-1"})
        self.w2 = create_envelope(self.witness, "witness-A", "witness", 2,
                                  "2026-12-01", {"event": "receipt-head-2"},
                                  self.w1.envelope_hash())
        self.anchor1 = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 1, "2026-12-01", [self.w1]
        )

    def verify(self, root_log=None, witness_log=None, copies=(), pin="root-old"):
        return verify_root_anchored_witness_log(
            root_log if root_log is not None else [self.anchor1],
            witness_log if witness_log is not None else [self.w1],
            self.registry, pin, "2026-12-01", copies,
        )

    def test_pinned_root_and_matching_witness_head(self):
        report = self.verify(copies=[RetainedRootHead(1, self.anchor1.envelope_hash())])
        self.assertEqual(report.root_log_status, "ROOT_LOG_HEAD_MATCHES_RETAINED_COPY")
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_ANCHORED")
        self.assertTrue(report.root_head_matches_retained_copy)
        self.assertFalse(report.rollback_proven)
        self.assertFalse(report.independence_proven)

    def test_root_key_pin_without_external_copy_does_not_prove_latestness(self):
        report = self.verify()
        self.assertEqual(report.root_log_status, "ROOT_KEY_PINNED_NO_EXTERNAL_COPY")
        self.assertFalse(report.root_head_matches_retained_copy)
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_ANCHORED")

    def test_witness_log_behind_root_anchor(self):
        root2 = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 2, "2026-12-01",
            [self.w1, self.w2], self.anchor1.envelope_hash()
        )
        report = self.verify(root_log=[self.anchor1, root2], witness_log=[self.w1],
            copies=[RetainedRootHead(2, root2.envelope_hash())])
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_BEHIND_ROOT_ANCHOR")

    def test_witness_log_tail_after_root_anchor_is_unanchored(self):
        report = self.verify(witness_log=[self.w1, self.w2])
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_UNANCHORED_TAIL")

    def test_witness_same_sequence_different_head_is_mismatch(self):
        fork = create_envelope(self.witness, "witness-A", "witness", 1,
                               "2026-12-01", {"event": "forked"})
        report = self.verify(witness_log=[fork])
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_ANCHOR_MISMATCH")

    def test_retained_root_copy_detects_root_log_truncation(self):
        root2 = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 2, "2026-12-01",
            [self.w1, self.w2], self.anchor1.envelope_hash()
        )
        report = self.verify(root_log=[self.anchor1],
            copies=[RetainedRootHead(2, root2.envelope_hash())])
        self.assertEqual(report.root_log_status, "ROOT_LOG_BEHIND_RETAINED_COPY")

    def test_disagreeing_root_copies_are_explicit_conflict(self):
        report = self.verify(copies=[
            RetainedRootHead(1, self.anchor1.envelope_hash()),
            RetainedRootHead(1, "a" * 64),
        ])
        self.assertEqual(report.root_log_status, "ROOT_LOG_HEAD_CONFLICT")

    def test_new_root_log_tail_is_not_silently_called_anchored(self):
        root2 = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 2, "2026-12-01",
            [self.w1, self.w2], self.anchor1.envelope_hash()
        )
        report = self.verify(root_log=[self.anchor1, root2],
            copies=[RetainedRootHead(1, self.anchor1.envelope_hash())],
            witness_log=[self.w1, self.w2])
        self.assertEqual(report.root_log_status, "ROOT_LOG_TAIL_UNANCHORED")

    def test_old_root_authorizes_successor_and_successor_signs_next_anchor(self):
        rotation = create_root_key_rotation(
            self.root_old, "offline-root", "root-old", 2, "2026-12-01",
            "root-new", self.registry["root-new"].public_key, 2,
            self.anchor1.envelope_hash()
        )
        anchor_new = create_witness_log_anchor(
            self.root_new, "offline-root", "root-new", 3, "2026-12-01",
            [self.w1, self.w2], rotation.envelope_hash()
        )
        report = self.verify(root_log=[self.anchor1, rotation, anchor_new],
            witness_log=[self.w1, self.w2])
        self.assertEqual(report.root_log_status, "ROOT_KEY_PINNED_NO_EXTERNAL_COPY")
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_ANCHORED")

    def test_old_key_cannot_sign_after_rotation(self):
        rotation = create_root_key_rotation(
            self.root_old, "offline-root", "root-old", 2, "2026-12-01",
            "root-new", self.registry["root-new"].public_key, 2,
            self.anchor1.envelope_hash()
        )
        invalid = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 3, "2026-12-01",
            [self.w1, self.w2], rotation.envelope_hash()
        )
        report = self.verify(root_log=[self.anchor1, rotation, invalid])
        self.assertEqual(report.root_log_status, "INVALID_ROOT_KEY_TRANSITION")


    def test_one_root_log_can_anchor_multiple_witnesses(self):
        other = create_envelope(self.other_witness, "witness-B", "other-witness", 1,
                                "2026-12-01", {"event": "other"})
        anchor_other = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 2, "2026-12-01",
            [other], self.anchor1.envelope_hash()
        )
        report = self.verify(root_log=[self.anchor1, anchor_other],
            witness_log=[self.w1],
            copies=[RetainedRootHead(2, anchor_other.envelope_hash())])
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_ANCHORED")
        self.assertEqual(report.root_log_status, "ROOT_LOG_HEAD_MATCHES_RETAINED_COPY")

    def test_root_cannot_reduce_a_witness_anchor_sequence(self):
        anchor_two = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 2, "2026-12-01",
            [self.w1, self.w2], self.anchor1.envelope_hash()
        )
        regressed = create_witness_log_anchor(
            self.root_old, "offline-root", "root-old", 3, "2026-12-01",
            [self.w1], anchor_two.envelope_hash()
        )
        report = self.verify(root_log=[self.anchor1, anchor_two, regressed],
            witness_log=[self.w1])
        self.assertEqual(report.root_log_status, "INVALID_ROOT_STATEMENT")

    def test_unpinned_root_is_rejected(self):
        report = self.verify(pin="root-new")
        self.assertEqual(report.root_log_status, "UNTRUSTED_PINNED_ROOT")

    def test_invalid_witness_signature_is_rejected(self):
        tampered = replace(self.w1, payload_json='{"event":"changed"}')
        report = self.verify(witness_log=[tampered])
        self.assertEqual(report.witness_log_status, "INVALID_WITNESS_LOG")


    def test_fork_after_anchor_sequence_is_detected_even_with_newer_tail(self):
        fork_one = create_envelope(self.witness, "witness-A", "witness", 1,
                                   "2026-12-01", {"event": "fork-1"})
        fork_two = create_envelope(self.witness, "witness-A", "witness", 2,
                                   "2026-12-01", {"event": "fork-2"},
                                   fork_one.envelope_hash())
        fork_three = create_envelope(self.witness, "witness-A", "witness", 3,
                                     "2026-12-01", {"event": "fork-3"},
                                     fork_two.envelope_hash())
        report = self.verify(witness_log=[fork_one, fork_two, fork_three])
        self.assertEqual(report.witness_log_status, "WITNESS_LOG_ANCHOR_MISMATCH")

    def test_root_log_hash_chain_tampering_is_rejected(self):
        tampered = replace(self.anchor1, payload_json='{"statement_type":"changed"}')
        report = self.verify(root_log=[tampered])
        self.assertEqual(report.root_log_status, "INVALID_ROOT_LOG")


if __name__ == "__main__":
    unittest.main()
