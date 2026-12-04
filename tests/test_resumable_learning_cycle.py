import copy
import unittest

from nca.cognition import Observation
from nca.learning_cycle import LearningCycleConfig
from nca.resumable_learning_cycle import ResumableLearningCycle


class ResumableLearningCycleTests(unittest.TestCase):
    def setUp(self):
        self.training = (
            Observation.create("train-1", "1\tB", "training-set"),
            Observation.create("train-2", "2\tA", "training-set"),
            Observation.create("train-4", "4\tA", "training-set"),
        )
        self.config = LearningCycleConfig(
            task_id="resume-parity", scope="integer inputs 0..8",
            max_modulus=2, test_budget=3, probe_min=0, probe_max=8,
        )

    def environment(self, value):
        return "A" if value % 2 == 0 else "B"

    def make_session(self):
        return ResumableLearningCycle(
            training_observations=self.training, config=self.config,
            execute_environment=self.environment,
            execution_provider="controlled-parity-fixture",
        )

    def test_pause_checkpoint_restore_resume_matches_uninterrupted(self):
        uninterrupted = self.make_session()
        uninterrupted.run()

        calls = []
        def counted_environment(value):
            calls.append(value)
            return self.environment(value)

        session = ResumableLearningCycle(
            training_observations=self.training, config=self.config,
            execute_environment=counted_environment,
            execution_provider="controlled-parity-fixture",
        )
        self.assertEqual(session.run(max_new_tests=1), "ACTIVE")
        session.pause()
        checkpoint = session.snapshot()
        restored = ResumableLearningCycle.restore(
            checkpoint, execute_environment=counted_environment,
        )
        self.assertEqual(restored.status, "PAUSED")
        self.assertEqual(len(restored.ledger.events), 2)
        with self.assertRaisesRegex(ValueError, "resumed"):
            restored.run()
        restored.resume()
        self.assertEqual(restored.run(), "COMPLETED")
        self.assertEqual(len(calls), 3)
        self.assertEqual(restored.executed_test_ids, uninterrupted.executed_test_ids)
        self.assertEqual(restored.ledger.snapshot(), uninterrupted.ledger.snapshot())
        self.assertEqual(restored.snapshot()["status"], "COMPLETED")

    def test_completed_checkpoint_is_idempotently_terminal(self):
        session = self.make_session()
        session.run()
        restored = ResumableLearningCycle.restore(
            session.snapshot(), execute_environment=self.environment,
        )
        self.assertEqual(restored.run(), "COMPLETED")
        self.assertEqual(restored.ledger.snapshot(), session.ledger.snapshot())

    def test_checkpoint_tampering_is_rejected(self):
        session = self.make_session()
        session.run(max_new_tests=1)
        session.pause()
        payload = copy.deepcopy(session.snapshot())
        payload["executed_test_ids"].append("resume-parity:probe:99")
        with self.assertRaisesRegex(ValueError, "unknown executed test"):
            ResumableLearningCycle.restore(payload, execute_environment=self.environment)

    def test_observation_hash_tampering_is_rejected(self):
        session = self.make_session()
        payload = session.snapshot()
        payload["training_observations"][0]["content"] = "99\tZ"
        with self.assertRaisesRegex(ValueError, "hash"):
            ResumableLearningCycle.restore(payload, execute_environment=self.environment)

    def test_pause_state_transition_is_enforced(self):
        session = self.make_session()
        session.pause()
        with self.assertRaisesRegex(ValueError, "active cycle"):
            session.pause()
        session.resume()
        session.run(max_new_tests=1)
        session.pause()
        with self.assertRaisesRegex(ValueError, "active cycle"):
            session.pause()
        session.resume()
        with self.assertRaisesRegex(ValueError, "paused cycle"):
            session.resume()


if __name__ == "__main__":
    unittest.main()
