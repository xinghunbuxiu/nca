import tempfile
import unittest
from pathlib import Path

from nca.cognition import Observation
from nca.knowledge_archive import KnowledgeArchive
from nca.learning_event_ledger import AppendOnlyLearningLedger
from nca.learning_cycle import LearningCycleConfig, run_learning_cycle
from nca.learning_persistence import (
    LearningPersistenceError, persist_learning_cycle, restore_candidate_ledger,
)


class LearningPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.training = (
            Observation.create("persist-train-1", "1\tB", "training-set"),
            Observation.create("persist-train-2", "2\tA", "training-set"),
            Observation.create("persist-train-4", "4\tA", "training-set"),
        )
        self.config = LearningCycleConfig(
            task_id="persist-parity", scope="integer inputs 0..8",
            max_modulus=2, test_budget=3, probe_min=0, probe_max=8,
        )
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.archive = KnowledgeArchive(root / "archive")
        self.event_ledger = AppendOnlyLearningLedger(root / "events.jsonl")

    def _run(self):
        return run_learning_cycle(
            training_observations=self.training,
            config=self.config,
            execute_environment=lambda value: "A" if value % 2 == 0 else "B",
            execution_provider="controlled-parity-fixture",
        )

    def test_persist_and_restore_candidate_revision_history(self):
        candidate_ledger, report = self._run()
        stored = persist_learning_cycle(
            session_id="session-001", training_observations=self.training,
            candidate_ledger=candidate_ledger, report=report,
            archive=self.archive, event_ledger=self.event_ledger,
        )
        self.assertEqual(len(stored["candidate_records"]), 2)
        self.assertEqual(len(self.event_ledger.read_events()), 1)
        restored = restore_candidate_ledger(
            candidate_record_blob_digests=stored["candidate_record_blob_digests"],
            archive=self.archive,
        )
        self.assertEqual(restored.snapshot(), candidate_ledger.snapshot())
        self.assertEqual(
            stored["ledger_event"]["payload"]["truth_status"], "NOT_ESTABLISHED"
        )
        replay = persist_learning_cycle(
            session_id="session-001", training_observations=self.training,
            candidate_ledger=candidate_ledger, report=report,
            archive=self.archive, event_ledger=self.event_ledger,
        )
        self.assertTrue(replay["idempotent_replay"])
        self.assertEqual(replay["candidate_record_blob_digests"],
                         stored["candidate_record_blob_digests"])
        self.assertEqual(len(self.event_ledger.read_events()), 1)

    def test_archive_records_are_valid_and_linked(self):
        candidate_ledger, report = self._run()
        stored = persist_learning_cycle(
            session_id="session-002", training_observations=self.training,
            candidate_ledger=candidate_ledger, report=report,
            archive=self.archive, event_ledger=self.event_ledger,
        )
        source = self.archive.get_record(stored["source_record_blob_digest"])
        event = self.archive.get_record(stored["learning_event_record_blob_digest"])
        self.assertEqual(source["record_type"], "source")
        self.assertEqual(event["record_type"], "learning_event")
        self.assertEqual(len(event["payload"]["output_refs"]), 2)
        self.assertEqual(event["payload"]["evaluation_status"], "PARTIAL")

    def test_restore_rejects_non_claim_archive_entry(self):
        candidate_ledger, report = self._run()
        stored = persist_learning_cycle(
            session_id="session-003", training_observations=self.training,
            candidate_ledger=candidate_ledger, report=report,
            archive=self.archive, event_ledger=self.event_ledger,
        )
        with self.assertRaisesRegex(LearningPersistenceError, "must be a claim"):
            restore_candidate_ledger(
                candidate_record_blob_digests=[stored["source_record_blob_digest"]],
                archive=self.archive,
            )


if __name__ == "__main__":
    unittest.main()
