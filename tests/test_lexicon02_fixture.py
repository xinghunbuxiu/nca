import unittest

from nca.lexicon02_fixture import (
    HiddenEvaluator, _GoldRecord, audit_learner_payload,
    audit_split_integrity, generate_fixture,
)


class Lexicon02FixtureTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_fixture(71)

    def test_deterministic_generation_for_fixed_seed(self):
        other = generate_fixture(71)
        self.assertEqual(self.fixture.training_input.to_json(), other.training_input.to_json())
        self.assertEqual(self.fixture.heldout_input.to_json(), other.heldout_input.to_json())

    def test_different_seed_changes_public_payload(self):
        self.assertNotEqual(self.fixture.training_input.to_json(),
                            generate_fixture(72).training_input.to_json())

    def test_learner_payload_allowlist_and_canaries(self):
        result = audit_learner_payload(
            self.fixture.training_input,
            forbidden_values=("hidden-concept-", "train-template-", "heldout-template-"))
        self.assertTrue(result["schema_valid"])
        self.assertFalse(result["hidden_fields_exposed"])
        self.assertEqual(result["observation_count"], 16)

    def test_train_and_heldout_are_disjoint(self):
        result = audit_split_integrity(self.fixture)
        self.assertTrue(result["split_integrity"])
        self.assertEqual(result["observation_id_overlap"], 0)
        self.assertEqual(result["context_family_overlap"], 0)
        self.assertEqual(result["train_context_families"], 4)
        self.assertEqual(result["heldout_context_families"], 3)

    def test_heldout_material_is_not_in_training_payload(self):
        train = {x.observation_id for x in self.fixture.training_input.observations}
        heldout = {x.observation_id for x in self.fixture.heldout_input.observations}
        self.assertEqual(len(train), 16)
        self.assertEqual(len(heldout), 12)
        self.assertFalse(train & heldout)

    def test_evaluator_returns_aggregate_only(self):
        predictions = {x.observation_id: [] for x in self.fixture.heldout_input.observations}
        result = self.fixture.evaluator.evaluate_segmentation(predictions)
        self.assertEqual(result["gold_span_count"], 12)
        self.assertEqual(result["true_positive"], 0)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        self.assertNotIn("concept_id", result)
        self.assertNotIn("target_span", result)

    def test_evaluator_rejects_training_ids(self):
        oid = self.fixture.training_input.observations[0].observation_id
        with self.assertRaisesRegex(ValueError, "unknown or non-heldout"):
            self.fixture.evaluator.evaluate_segmentation({oid: []})

    def test_evaluator_scores_spans_without_revealing_them(self):
        records = self.fixture.evaluator._HiddenEvaluator__records
        predictions = {x.observation_id: [x.target_span]
                       for x in records if x.split == "heldout"}
        result = self.fixture.evaluator.evaluate_segmentation(predictions)
        self.assertEqual(result["f1"], 1.0)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        self.assertNotIn("target_span", result)

    def test_grounding_metric_reports_pairwise_aggregates(self):
        predictions = {x.observation_id: "one-cluster"
                       for x in self.fixture.heldout_input.observations}
        result = self.fixture.evaluator.evaluate_grounding_clusters(predictions)
        self.assertEqual(result["case_count"], 12)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        self.assertNotIn("concept_id", result)
        self.assertNotIn("pair_labels", result)

    def test_oracle_canary_mutation_does_not_change_learner_payload(self):
        before = self.fixture.training_input.to_json()
        original = self.fixture.evaluator._HiddenEvaluator__records
        perfect = {x.observation_id: [x.target_span]
                   for x in original if x.split == "heldout"}
        self.assertEqual(self.fixture.evaluator.evaluate_segmentation(perfect)["f1"], 1.0)
        changed = [_GoldRecord(x.observation_id, (0, 1), "CANARY-LABEL",
                               "CANARY-FAMILY", x.split) for x in original]
        mutated = HiddenEvaluator(changed)
        self.assertEqual(mutated.evaluate_segmentation(perfect)["f1"], 0.0)
        self.assertEqual(before, self.fixture.training_input.to_json())
        audit_learner_payload(self.fixture.training_input,
                              forbidden_values=("CANARY-LABEL", "CANARY-FAMILY"))

    def test_duplicate_prediction_spans_count_once(self):
        item = self.fixture.heldout_input.observations[0]
        result = self.fixture.evaluator.evaluate_segmentation(
            {item.observation_id: [(0, 1), (0, 1)]})
        self.assertEqual(result["predicted_span_count"], 1)

    def test_invalid_prediction_span_is_rejected(self):
        item = self.fixture.heldout_input.observations[0]
        with self.assertRaisesRegex(ValueError, "valid integer pair"):
            self.fixture.evaluator.evaluate_segmentation({item.observation_id: [(2, 2)]})


if __name__ == "__main__":
    unittest.main()
