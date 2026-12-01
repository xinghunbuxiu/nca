import unittest
from nca.checkpoint_gossip import create_checkpoint_receipt, verify_checkpoint_gossip
from nca.ledger import create_checkpoint
from nca.signatures import PublicKeyRecord, generate_keypair


class CheckpointGossipTests(unittest.TestCase):
    def setUp(self):
        self.writer, writer_pub = generate_keypair()
        self.authority, authority_pub = generate_keypair()
        self.node_a, a_pub = generate_keypair()
        self.node_b, b_pub = generate_keypair()
        self.node_c, c_pub = generate_keypair()
        self.registry = {
            "writer": PublicKeyRecord("ledger-writer", "writer", writer_pub),
            "authority": PublicKeyRecord("checkpoint-authority", "authority", authority_pub),
            "a": PublicKeyRecord("node-a", "a", a_pub),
            "b": PublicKeyRecord("node-b", "b", b_pub),
            "c": PublicKeyRecord("node-c", "c", c_pub),
        }

    def checkpoint(self, sequence, head):
        return create_checkpoint(
            self.authority, "checkpoint-authority", "authority", sequence,
            "2026-12-01", "ledger-1", "ledger-writer", sequence, head,
            None if sequence == 1 else "prior-checkpoint-hash",
        )

    def receipt(self, key, source, seq, checkpoint, previous=None):
        return create_checkpoint_receipt(
            key, source, source[-1], seq, "2026-12-01", checkpoint, previous,
        )

    def test_matching_peer_views_are_consistent(self):
        cp = self.checkpoint(5, "head-5")
        a = self.receipt(self.node_a, "node-a", 1, cp)
        b = self.receipt(self.node_b, "node-b", 1, cp)
        report = verify_checkpoint_gossip(
            {"node-a": [a], "node-b": [b]}, self.registry, "2026-12-01",
            {"node-a", "node-b"},
        )
        self.assertEqual(report.status, "CONSISTENT")
        self.assertFalse(report.rollback_proven)
        self.assertFalse(report.independence_proven)

    def test_same_sequence_different_head_is_equivocation(self):
        a_cp = self.checkpoint(5, "head-A")
        b_cp = self.checkpoint(5, "head-B")
        a = self.receipt(self.node_a, "node-a", 1, a_cp)
        b = self.receipt(self.node_b, "node-b", 1, b_cp)
        report = verify_checkpoint_gossip({"node-a": [a], "node-b": [b]}, self.registry, "2026-12-01")
        self.assertEqual(report.status, "EQUIVOCATION")
        self.assertFalse(report.rollback_proven)

    def test_older_peer_view_is_stale_not_proven_rollback(self):
        latest = self.checkpoint(8, "head-8")
        older = self.checkpoint(6, "head-6")
        a = self.receipt(self.node_a, "node-a", 1, latest)
        b = self.receipt(self.node_b, "node-b", 1, older)
        report = verify_checkpoint_gossip({"node-a": [a], "node-b": [b]}, self.registry, "2026-12-01")
        self.assertEqual(report.status, "STALE_OR_BEHIND")
        self.assertFalse(report.rollback_proven)

    def test_receipt_chain_regression_is_detected(self):
        latest = self.checkpoint(8, "head-8")
        older = self.checkpoint(6, "head-6")
        first = self.receipt(self.node_a, "node-a", 1, latest)
        second = self.receipt(self.node_a, "node-a", 2, older, first.envelope_hash())
        report = verify_checkpoint_gossip({"node-a": [first, second]}, self.registry, "2026-12-01")
        self.assertEqual(report.status, "RECEIPT_REGRESSION")

    def test_missing_peer_is_incomplete_not_attack(self):
        cp = self.checkpoint(5, "head-5")
        a = self.receipt(self.node_a, "node-a", 1, cp)
        report = verify_checkpoint_gossip({"node-a": [a]}, self.registry, "2026-12-01", {"node-a", "node-b"})
        self.assertEqual(report.status, "INCOMPLETE_PEERS")
        self.assertEqual(report.missing_retainers, ("node-b",))

    def test_tampered_embedded_checkpoint_is_rejected(self):
        from dataclasses import replace
        cp = self.checkpoint(5, "head-5")
        receipt = self.receipt(self.node_a, "node-a", 1, cp)
        altered = replace(receipt, payload_json=receipt.payload_json.replace("head-5", "head-X"))
        report = verify_checkpoint_gossip({"node-a": [altered]}, self.registry, "2026-12-01")
        self.assertEqual(report.status, "INVALID_RECEIPT_CHAIN")

    def test_unexpected_peer_is_reported(self):
        cp = self.checkpoint(5, "head-5")
        a = self.receipt(self.node_a, "node-a", 1, cp)
        report = verify_checkpoint_gossip({"node-a": [a]}, self.registry, "2026-12-01", {"node-b"})
        self.assertEqual(report.status, "INCOMPLETE_PEERS")
        self.assertTrue(any(x.startswith("UNEXPECTED_RETAINER") for x in report.findings))


if __name__ == "__main__":
    unittest.main()
