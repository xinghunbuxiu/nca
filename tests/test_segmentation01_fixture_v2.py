import unittest

from nca.segmentation01_fixture_v2 import (
    audit_segmentation01_fixture,
    generate_segmentation01_fixture,
)


class Segmentation01FixtureV2Tests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_segmentation01_fixture(91)

    def test_generation_is_deterministic_for_fixed_seed(self):
        other = generate_segmentation01_fixture(91)
        self.assertEqual(self.fixture.training.to_json(), other.training.to_json())
        self.assertEqual(self.fixture.heldout.to_json(), other.heldout.to_json())

    def test_seed_changes_public_material(self):
        other = generate_segmentation01_fixture(92)
        self.assertNotEqual(self.fixture.training.to_json(), other.training.to_json())

    def test_variable_lengths_and_group_isolation(self):
        audit = audit_segmentation01_fixture(self.fixture)
        self.assertEqual(audit["variable_known_unit_lengths"], [1, 2, 3, 4, 5])
        self.assertTrue(audit["split_integrity"])
        self.assertEqual(audit["observation_id_overlap"], 0)
        self.assertEqual(audit["context_family_overlap"], 0)
        self.assertEqual(audit["training_observations"], 24)
        self.assertEqual(audit["heldout_observations"], 10)

    def test_public_payload_contains_only_raw_text_and_opaque_id(self):
        for dataset in (self.fixture.training, self.fixture.heldout):
            payload = dataset.to_dict()
            self.assertEqual(set(payload), {"schema_version", "observations"})
            for row in payload["observations"]:
                self.assertEqual(set(row), {"observation_id", "text"})
                self.assertNotIn("family", row)
                self.assertNotIn("target_span", row)
                self.assertNotIn("split", row)

    def test_unseen_expression_cases_are_hidden_from_learner(self):
        records = self.fixture.evaluator._HiddenSegmentationEvaluator__records
        unseen_ids = {
            row.observation_id for row in records
            if row.split == "heldout" and not row.known_expression_case
        }
        self.assertEqual(len(unseen_ids), 2)
        public_ids = {row.observation_id for row in self.fixture.heldout.observations}
        self.assertTrue(unseen_ids <= public_ids)
        for row in self.fixture.heldout.observations:
            self.assertNotIn("known_expression_case", row.to_dict())

    def test_empty_predictions_are_explicit_zero_baseline(self):
        predictions = {row.observation_id: [] for row in self.fixture.heldout.observations}
        result = self.fixture.evaluator.evaluate(predictions)
        self.assertEqual(result["exact_span_f1"], 0.0)
        self.assertEqual(result["boundary_f1"], 0.0)
        self.assertEqual(result["predicted_span_count"], 0)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        self.assertNotIn("target_spans", result)

    def test_evaluator_returns_perfect_aggregate_without_disclosing_gold(self):
        records = self.fixture.evaluator._HiddenSegmentationEvaluator__records
        predictions = {
            row.observation_id: list(row.target_spans)
            for row in records if row.split == "heldout"
        }
        result = self.fixture.evaluator.evaluate(predictions)
        self.assertEqual(result["exact_span_f1"], 1.0)
        self.assertEqual(result["boundary_f1"], 1.0)
        self.assertEqual(result["unseen_expression_false_positive_spans"], 0)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        self.assertNotIn("target_spans", result)

    def test_unseen_expression_false_positive_is_counted(self):
        records = self.fixture.evaluator._HiddenSegmentationEvaluator__records
        unseen_id = next(
            row.observation_id for row in records
            if row.split == "heldout" and not row.known_expression_case
        )
        result = self.fixture.evaluator.evaluate({unseen_id: [(0, 1)]})
        self.assertEqual(result["unseen_expression_false_positive_spans"], 1)
        self.assertEqual(result["exact_span_false_positive"], 1)

    def test_training_ids_are_rejected_by_evaluator(self):
        training_id = self.fixture.training.observations[0].observation_id
        with self.assertRaisesRegex(ValueError, "unknown or non-heldout"):
            self.fixture.evaluator.evaluate({training_id: []})

    def test_duplicate_spans_are_counted_once(self):
        row = self.fixture.heldout.observations[0]
        result = self.fixture.evaluator.evaluate({row.observation_id: [(0, 1), (0, 1)]})
        self.assertEqual(result["predicted_span_count"], 1)

    def test_invalid_spans_are_rejected(self):
        row = self.fixture.heldout.observations[0]
        for invalid in ([(2, 2)], [(-1, 2)], [(0, "1")], [(0, 1, 2)], [(0, 999)]):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "valid in-range integer pair"):
                    self.fixture.evaluator.evaluate({row.observation_id: invalid})


if __name__ == "__main__":
    unittest.main()
