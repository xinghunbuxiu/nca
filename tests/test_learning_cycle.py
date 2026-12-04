import unittest

from nca.cognition import Observation
from nca.learning_cycle import (
    LearningCycleConfig, parse_numeric_observations, run_learning_cycle,
)


class LearningCycleTests(unittest.TestCase):
    def setUp(self):
        self.training = (
            Observation.create("train-1", "1\\tB", "training-set"),
            Observation.create("train-2", "2\\tA", "training-set"),
            Observation.create("train-4", "4\\tA", "training-set"),
        )
        self.config = LearningCycleConfig(
            task_id="parity-task", scope="integer inputs 0..8",
            max_modulus=2, test_budget=3, probe_min=0, probe_max=8,
        )

    def test_raw_observation_to_induction_test_and_revision(self):
        calls = []
        def environment(value):
            calls.append(value)
            return "A" if value % 2 == 0 else "B"

        ledger, report = run_learning_cycle(
            training_observations=self.training, config=self.config,
            execute_environment=environment, execution_provider="controlled-parity-fixture",
        )
        self.assertEqual(len(report.raw_observation_ids), 3)
        self.assertEqual(set(report.induced_candidate_ids), {"modulo-2", "threshold-1"})
        self.assertGreater(len(report.proposed_test_ids), 0)
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(report.executed_test_ids), 3)
        self.assertEqual(report.remaining_test_budget, 0)
        statuses = {row[0]: row[1:] for row in report.candidate_statuses}
        self.assertIn("SUPPORTED", statuses["modulo-2"])
        self.assertIn("CHALLENGED", statuses["threshold-1"])
        self.assertEqual(len(ledger.events), 6)
        self.assertTrue(all(item in report.unresolved_candidate_ids for item in report.induced_candidate_ids))
        self.assertTrue(any("not truth verification" in item for item in report.limitations))

    def test_zero_budget_does_not_execute_environment(self):
        calls = []
        config = LearningCycleConfig(
            task_id="no-test", scope="bounded", max_modulus=2,
            test_budget=0, probe_min=0, probe_max=8,
        )
        ledger, report = run_learning_cycle(
            training_observations=self.training, config=config,
            execute_environment=lambda value: calls.append(value) or "A",
            execution_provider="fixture",
        )
        self.assertEqual(calls, [])
        self.assertEqual(ledger.events, ())
        self.assertEqual(report.remaining_test_budget, 0)
        self.assertEqual(len(report.induced_candidate_ids), 2)

    def test_parser_rejects_unstructured_material(self):
        with self.assertRaisesRegex(ValueError, "integer<TAB>label"):
            parse_numeric_observations((
                Observation.create("bad", "one means A", "user"),
            ))

    def test_environment_is_required_and_declared(self):
        with self.assertRaisesRegex(ValueError, "execution_provider"):
            run_learning_cycle(
                training_observations=self.training, config=self.config,
                execute_environment=lambda value: "A", execution_provider=" ",
            )

    def test_duplicate_training_input_rejected(self):
        rows = self.training + (
            Observation.create("train-1b", "1\\tA", "second-source"),
        )
        with self.assertRaisesRegex(ValueError, "unique"):
            run_learning_cycle(
                training_observations=rows, config=self.config,
                execute_environment=lambda value: "A", execution_provider="fixture",
            )


if __name__ == "__main__":
    unittest.main()
