import tempfile
import unittest
from pathlib import Path

from nca.learning_event_ledger import (
    AppendOnlyLearningLedger, GENESIS, LearningLedgerError,
    seal_event, validate_event_chain,
)


class LearningEventLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "events.jsonl"
        self.ledger = AppendOnlyLearningLedger(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def append_one(self, operation="op:1", payload=None):
        return self.ledger.append(
            operation_id=operation, event_id="event:" + operation,
            event_type="LEARNING_COMPLETED", occurred_at="2026-12-07T12:00:00Z",
            actor="worker:test", payload=payload or {"source": "sha256:" + "a" * 64},
        )

    def test_first_event_uses_genesis_and_sequence_one(self):
        event = self.append_one()
        self.assertEqual(event["sequence"], 1)
        self.assertEqual(event["previous_event_digest"], GENESIS)
        self.assertEqual(self.ledger.head()["event_digest"], event["event_digest"])

    def test_append_builds_contiguous_hash_chain(self):
        first = self.append_one()
        second = self.append_one("op:2")
        self.assertEqual(second["sequence"], 2)
        self.assertEqual(second["previous_event_digest"], first["event_digest"])
        self.assertEqual(validate_event_chain(self.ledger.read_events())["event_count"], 2)

    def test_retry_with_same_operation_and_payload_is_idempotent(self):
        first = self.append_one()
        retry = self.append_one()
        self.assertEqual(first, retry)
        self.assertEqual(len(self.ledger.read_events()), 1)

    def test_reused_operation_id_with_different_payload_is_rejected(self):
        self.append_one()
        with self.assertRaisesRegex(LearningLedgerError, "idempotency conflict"):
            self.append_one(payload={"different": True})

    def test_mutated_event_is_detected(self):
        self.append_one()
        data = self.path.read_text(encoding="utf-8").replace("LEARNING_COMPLETED", "LEARNING_REVIEWED")
        self.path.write_text(data, encoding="utf-8")
        with self.assertRaisesRegex(LearningLedgerError, "event digest mismatch"):
            self.ledger.read_events()

    def test_reordered_or_missing_sequence_is_detected(self):
        first = self.append_one()
        second = self.append_one("op:2")
        with self.assertRaisesRegex(LearningLedgerError, "sequence discontinuity"):
            validate_event_chain([second, first])

    def test_previous_digest_tampering_is_detected(self):
        first = self.append_one()
        second = self.append_one("op:2")
        second["previous_event_digest"] = GENESIS
        second = seal_event(second)
        with self.assertRaisesRegex(LearningLedgerError, "previous event digest"):
            validate_event_chain([first, second])

    def test_timestamp_requires_timezone_aware_iso8601(self):
        event = self.append_one()
        event["occurred_at"] = "2026-12-07T12:00:00"
        event = seal_event(event)
        with self.assertRaisesRegex(LearningLedgerError, "timezone offset"):
            validate_event_chain([event])

    def test_duplicate_event_id_is_rejected(self):
        first = self.append_one()
        duplicate = dict(first, operation_id="op:2", sequence=2,
                         previous_event_digest=first["event_digest"])
        duplicate = seal_event(duplicate)
        with self.assertRaisesRegex(LearningLedgerError, "duplicate event_id"):
            validate_event_chain([first, duplicate])

    def test_duplicate_operation_id_in_chain_is_rejected(self):
        first = self.append_one()
        duplicate = dict(first, sequence=2, previous_event_digest=first["event_digest"])
        duplicate = seal_event(duplicate)
        with self.assertRaisesRegex(LearningLedgerError, "duplicate operation_id"):
            validate_event_chain([first, duplicate])

    def test_incomplete_trailing_event_is_not_silently_repaired(self):
        self.append_one()
        with self.path.open("ab") as stream:
            stream.write(b'{"partial":')
        with self.assertRaisesRegex(LearningLedgerError, "incomplete trailing event"):
            self.ledger.read_events()


if __name__ == "__main__":
    unittest.main()
