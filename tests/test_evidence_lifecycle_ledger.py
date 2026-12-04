import tempfile
import unittest
from pathlib import Path

from nca.evidence_lifecycle import EvidenceLifecycle
from nca.evidence_lifecycle_ledger import (
    append_lifecycle_events,
    verify_lifecycle_snapshot,
)
from nca.ledger import (
    LedgerError,
    append_checkpoint,
    create_checkpoint,
    read_envelope_log,
)
from nca.signatures import PublicKeyRecord, generate_keypair, verify_chain


class EvidenceLifecycleSignedLedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ledger_path = self.root / "node" / "events.jsonl"
        self.checkpoint_path = self.root / "external" / "checkpoints.jsonl"
        self.writer, writer_public = generate_keypair()
        self.authority, authority_public = generate_keypair()
        self.registry = {
            "writer": PublicKeyRecord("nca-node", "writer", writer_public),
            "authority": PublicKeyRecord("external-authority", "authority", authority_public),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def append(self, lifecycle):
        return append_lifecycle_events(
            self.ledger_path, lifecycle, self.writer, "nca-node",
            "writer", self.registry, "2026-12-03",
        )

    def checkpoint(self):
        entries = read_envelope_log(self.ledger_path)
        existing = read_envelope_log(self.checkpoint_path)
        head = entries[-1]
        envelope = create_checkpoint(
            self.authority, "external-authority", "authority",
            len(existing) + 1, "2026-12-03", "nca-2-0z-events",
            "nca-node", len(entries), head.envelope_hash(),
            existing[-1].envelope_hash() if existing else None,
        )
        append_checkpoint(
            self.checkpoint_path, envelope, self.registry, "2026-12-03",
        )

    def verify(self, lifecycle):
        return verify_lifecycle_snapshot(
            lifecycle.snapshot(), read_envelope_log(self.ledger_path),
            read_envelope_log(self.checkpoint_path), self.registry,
            "2026-12-03", "nca-2-0z-events",
        )

    def test_rejected_only_event_is_detected_when_snapshot_omits_it(self):
        lifecycle = EvidenceLifecycle()
        lifecycle.observe("我猜树可能属于动物", "user")
        self.assertEqual(self.append(lifecycle), 1)
        self.checkpoint()

        omitted = EvidenceLifecycle().snapshot()
        result = verify_lifecycle_snapshot(
            omitted, read_envelope_log(self.ledger_path),
            read_envelope_log(self.checkpoint_path), self.registry,
            "2026-12-03", "nca-2-0z-events",
        )
        self.assertEqual(result.status, "EVENT_HISTORY_MISMATCH")
        self.assertFalse(result.history_matches)
        self.assertFalse(result.fully_anchored)

    def test_valid_event_history_requires_external_checkpoint(self):
        lifecycle = EvidenceLifecycle()
        lifecycle.observe("我猜树可能属于动物", "user")
        lifecycle.observe("树属于植物", "source-A")
        self.assertEqual(self.append(lifecycle), 2)

        unanchored = self.verify(lifecycle)
        self.assertEqual(unanchored.status, "NO_CHECKPOINT")
        self.assertTrue(unanchored.history_matches)
        self.assertFalse(unanchored.fully_anchored)

        self.checkpoint()
        anchored = self.verify(lifecycle)
        self.assertEqual(anchored.status, "ANCHORED")
        self.assertTrue(anchored.history_matches)
        self.assertTrue(anchored.fully_anchored)

    def test_new_signed_tail_remains_unanchored_until_next_checkpoint(self):
        lifecycle = EvidenceLifecycle()
        lifecycle.observe("树属于植物", "source-A")
        self.append(lifecycle)
        self.checkpoint()

        lifecycle.observe("植物需要水", "source-B")
        self.assertEqual(self.append(lifecycle), 1)
        result = self.verify(lifecycle)
        self.assertEqual(result.status, "UNANCHORED_TAIL")
        self.assertTrue(result.history_matches)
        self.assertFalse(result.fully_anchored)
        self.assertEqual(result.ledger_report.unanchored_entries, 1)


    def _exercise_writer_key_transition(self, old_key_status):
        old_private, old_public = generate_keypair()
        new_private, new_public = generate_keypair()
        old_record = PublicKeyRecord(
            "nca-node", "writer-old", old_public,
            active_from="2026-01-01",
            **{old_key_status: "2026-06-01"},
        )
        new_record = PublicKeyRecord(
            "nca-node", "writer-new", new_public,
            active_from="2026-06-01",
        )
        self.registry["writer-old"] = old_record
        self.registry["writer-new"] = new_record

        lifecycle = EvidenceLifecycle()
        lifecycle.observe("树属于植物", "source-A")
        self.assertEqual(append_lifecycle_events(
            self.ledger_path, lifecycle, old_private, "nca-node",
            "writer-old", self.registry, "2026-05-01",
        ), 1)

        lifecycle.observe("植物需要水", "source-B")
        self.assertEqual(append_lifecycle_events(
            self.ledger_path, lifecycle, new_private, "nca-node",
            "writer-new", self.registry, "2026-12-03",
        ), 1)

        entries = read_envelope_log(self.ledger_path)
        chain = verify_chain(entries, self.registry, "2026-12-03")
        self.assertEqual(len(chain.results), 2)
        self.assertEqual(
            chain.results[0].status,
            "VALID_PRE_REVOCATION" if old_key_status == "revoked_at"
            else "VALID_PRE_COMPROMISE",
        )
        self.assertFalse(chain.results[0].trusted_now)
        self.assertEqual(chain.results[1].status, "VALID")
        self.assertTrue(chain.results[1].trusted_now)

        self.checkpoint()
        report = verify_lifecycle_snapshot(
            lifecycle.snapshot(), entries, read_envelope_log(self.checkpoint_path),
            self.registry, "2026-12-03", "nca-2-0z-events",
        )
        self.assertEqual(report.status, "ANCHORED")
        self.assertTrue(report.history_matches)
        self.assertTrue(report.fully_anchored)
        return chain, report

    def test_writer_key_rotation_preserves_chain_across_revocation(self):
        self._exercise_writer_key_transition("revoked_at")

    def test_writer_key_rotation_preserves_history_but_withholds_compromised_key_trust(self):
        self._exercise_writer_key_transition("compromised_from")

    def test_append_refuses_mutated_invalid_lifecycle_before_signing(self):
        lifecycle = EvidenceLifecycle()
        lifecycle.observe("树属于植物", "source-A")
        lifecycle.events[0]["sequence"] = 9

        with self.assertRaisesRegex(LedgerError, "lifecycle history is invalid"):
            self.append(lifecycle)
        self.assertFalse(self.ledger_path.exists())

    def test_idempotent_append_still_verifies_existing_signature_chain(self):
        lifecycle = EvidenceLifecycle()
        lifecycle.observe("树属于植物", "source-A")
        self.append(lifecycle)
        contents = self.ledger_path.read_text(encoding="utf-8")
        self.ledger_path.write_text(
            contents.replace('"signature_b64":"', '"signature_b64":"!'),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(LedgerError, "signature chain is invalid"):
            self.append(lifecycle)

    def test_append_is_idempotent_for_existing_matching_prefix(self):
        lifecycle = EvidenceLifecycle()
        lifecycle.observe("树属于植物", "source-A")
        self.assertEqual(self.append(lifecycle), 1)
        self.assertEqual(self.append(lifecycle), 0)
        self.assertEqual(len(read_envelope_log(self.ledger_path)), 1)

    def test_append_refuses_divergent_snapshot_prefix(self):
        original = EvidenceLifecycle()
        original.observe("树属于植物", "source-A")
        self.append(original)

        different = EvidenceLifecycle()
        different.observe("树属于动物", "source-A")
        with self.assertRaisesRegex(LedgerError, "diverges"):
            self.append(different)

    def test_checkpoint_detects_signed_ledger_truncation(self):
        lifecycle = EvidenceLifecycle()
        lifecycle.observe("我猜树可能属于动物", "user")
        lifecycle.observe("树属于植物", "source-A")
        self.append(lifecycle)
        self.checkpoint()

        entries = read_envelope_log(self.ledger_path)
        self.ledger_path.write_text(
            __import__("json").dumps(
                entries[0].to_dict(), sort_keys=True, separators=(",", ":")
            ) + "\n",
            encoding="utf-8",
        )
        result = self.verify(lifecycle)
        self.assertEqual(result.status, "CHECKPOINT_MISMATCH")
        self.assertFalse(result.history_matches)
        self.assertFalse(result.fully_anchored)


if __name__ == "__main__":
    unittest.main()
