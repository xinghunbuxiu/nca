import unittest

from nca.segmentation01_fixture_v2 import generate_segmentation01_fixture
from nca.segmentation01_process_v2 import evaluate_segmentation01_in_isolated_process


class Segmentation01EvaluatorProcessV2Tests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_segmentation01_fixture(101)

    def test_worker_returns_aggregate_only_metrics(self):
        predictions = {row.observation_id: [] for row in self.fixture.heldout.observations}
        result = evaluate_segmentation01_in_isolated_process(self.fixture, predictions)
        self.assertEqual(result["heldout_case_count"], 10)
        self.assertEqual(result["gold_span_count"], 16)
        self.assertEqual(result["exact_span_f1"], 0.0)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        self.assertNotIn("target_spans", result)
        self.assertNotIn("family_id", result)
        self.assertNotIn("known_expression_case", result)

    def test_worker_scores_perfect_predictions_without_returning_gold(self):
        records = self.fixture.evaluator._HiddenSegmentationEvaluator__records
        predictions = {
            row.observation_id: list(row.target_spans)
            for row in records if row.split == "heldout"
        }
        result = evaluate_segmentation01_in_isolated_process(self.fixture, predictions)
        self.assertEqual(result["exact_span_f1"], 1.0)
        self.assertEqual(result["boundary_f1"], 1.0)
        self.assertEqual(result["unseen_expression_false_positive_spans"], 0)

    def test_worker_rejects_training_observation_predictions(self):
        training_id = self.fixture.training.observations[0].observation_id
        with self.assertRaisesRegex(RuntimeError, "unknown or non-heldout"):
            evaluate_segmentation01_in_isolated_process(self.fixture, {training_id: []})

    def test_worker_rejects_out_of_range_spans(self):
        row = self.fixture.heldout.observations[0]
        with self.assertRaisesRegex(RuntimeError, "valid in-range integer pair"):
            evaluate_segmentation01_in_isolated_process(
                self.fixture, {row.observation_id: [(0, 99999)]}
            )


if __name__ == "__main__":
    unittest.main()
