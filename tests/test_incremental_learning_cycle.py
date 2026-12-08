import copy
import unittest

from nca.cognition import Observation
from nca.incremental_learning_cycle import IncrementalLearningCycle
from nca.learning_cycle import LearningCycleConfig


class IncrementalLearningCycleTests(unittest.TestCase):
    def setUp(self):
        self.initial = (
            Observation.create("base-1", "1\tB", "base"),
            Observation.create("base-2", "2\tA", "base"),
            Observation.create("base-4", "4\tA", "base"),
        )
        self.config = LearningCycleConfig(
            task_id="incremental-parity", scope="integer inputs",
            max_modulus=4, test_budget=2, probe_min=0, probe_max=8,
        )
        self.session = IncrementalLearningCycle(
            initial_observations=self.initial, config=self.config,
            execution_provider="declared-material-source",
        )

    def add(self, oid, row):
        return self.session.add_material(
            Observation.create(oid, row, "new-material-source")
        )

    def test_new_material_is_appended_without_mutating_original(self):
        original = tuple(self.session.initial_observations)
        self.add("new-6", "6\tA")
        self.assertEqual(self.session.initial_observations, original)
        self.assertEqual(len(self.session.materials), 1)
        self.assertEqual(self.session.materials[0].content, "6\tA")

    def test_support_and_challenge_are_both_retained(self):
        self.add("new-6", "6\tA")
        self.add("new-3", "3\tA")
        statuses = [a.status for a in self.session.assessments]
        self.assertIn("SUPPORTS", statuses)
        self.assertIn("CHALLENGES", statuses)
        self.assertTrue(any(
            self.session.ledger.current(cid).status == "CONFLICTED"
            for cid in (r.rule_id for r in self.session.rules.values())
        ))

    def test_uncovered_bucket_is_recorded_as_unknown(self):
        self.add("new-3", "3\tA")
        unknown = [a for a in self.session.assessments if a.status == "UNKNOWN"]
        self.assertTrue(unknown)
        self.assertTrue(all(a.predicted_outcome is None for a in unknown))

    def test_duplicate_retry_is_idempotent_and_collision_rejected(self):
        observation = Observation.create("retry-6", "6\tA", "new-material-source")
        first = self.session.add_material(observation)
        before = self.session.snapshot()
        second = self.session.add_material(observation)
        self.assertEqual(first, second)
        self.assertEqual(before, self.session.snapshot())
        with self.assertRaisesRegex(ValueError, "different content"):
            self.session.add_material(
                Observation.create("retry-6", "6\tB", "new-material-source")
            )

    def test_checkpoint_restore_replays_all_material_and_history(self):
        self.add("new-6", "6\tA")
        self.add("new-3", "3\tA")
        payload = self.session.snapshot()
        restored = IncrementalLearningCycle.restore(copy.deepcopy(payload))
        self.assertEqual(restored.snapshot(), payload)
        self.assertEqual(restored.ledger.snapshot(), self.session.ledger.snapshot())

    def test_tampered_material_checkpoint_is_rejected(self):
        self.add("new-6", "6\tA")
        payload = copy.deepcopy(self.session.snapshot())
        payload["materials"][0]["content"] = "8\tA"
        with self.assertRaises(ValueError):
            IncrementalLearningCycle.restore(payload)

    def test_old_candidates_are_never_removed(self):
        old_ids = {r.rule_id for r in self.session.rules.values()}
        self.add("new-6", "6\tA")
        self.add("new-3", "3\tA")
        self.assertTrue(old_ids.issubset(self.session.rules))
        candidate_ids = {row["candidate_id"] for row in self.session.ledger.snapshot()["candidates"]}
        self.assertTrue(old_ids.issubset(candidate_ids))
        self.assertGreater(len(candidate_ids), len(old_ids))


if __name__ == "__main__":
    unittest.main()
