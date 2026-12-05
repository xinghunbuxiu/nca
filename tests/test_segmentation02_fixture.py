import unittest

from nca.segmentation02_fixture import (
    audit_segmentation02_fixture, generate_segmentation02_fixture,
)
from nca.segmentation02_process import evaluate_segmentation02_in_isolated_process


class Segmentation02FixtureTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_segmentation02_fixture(812)

    def test_deterministic_and_seed_sensitive(self):
        same = generate_segmentation02_fixture(812)
        other = generate_segmentation02_fixture(813)
        self.assertEqual(self.fixture.training.to_json(), same.training.to_json())
        self.assertEqual(self.fixture.validation.to_json(), same.validation.to_json())
        self.assertEqual(self.fixture.final_heldout.to_json(), same.final_heldout.to_json())
        self.assertNotEqual(self.fixture.training.to_json(), other.training.to_json())

    def test_three_way_family_and_id_isolation(self):
        audit = audit_segmentation02_fixture(self.fixture)
        self.assertTrue(audit["split_integrity"])
        self.assertEqual(audit["observation_id_overlap"], 0)
        self.assertEqual(audit["context_family_overlap"], 0)
        self.assertEqual(audit["observation_counts"], {
            "train": 24, "validation": 10, "final_heldout": 10,
        })
        self.assertEqual(audit["variable_unit_lengths"], [1,2,3,4,5])

    def test_public_payload_is_raw_text_and_opaque_id_only(self):
        for dataset in (self.fixture.training, self.fixture.validation,
                        self.fixture.final_heldout):
            self.assertEqual(set(dataset.to_dict()), {"schema_version","observations"})
            for row in dataset.observations:
                self.assertEqual(set(row.to_dict()), {"observation_id","text"})
                self.assertNotIn("family", row.to_dict())
                self.assertNotIn("target", row.to_dict())
                self.assertNotIn("split", row.to_dict())

    def test_private_canary_never_enters_public_payload(self):
        audit = audit_segmentation02_fixture(self.fixture)
        self.assertTrue(audit["canary_absent_from_public_payloads"])
        self.assertNotIn("NCA02-GOLD-PRIVATE-7F31",
                         self.fixture.training.to_json()+self.fixture.validation.to_json()
                         +self.fixture.final_heldout.to_json())

    def test_validation_contains_known_and_unknown_cases(self):
        records = self.fixture.evaluator._HiddenSegmentation02Evaluator__records
        validation = [r for r in records if r.split == "validation"]
        self.assertEqual(sum(r.unknown_case for r in validation), 2)
        self.assertEqual(sum(not r.unknown_case for r in validation), 8)

    def test_final_heldout_is_present_but_not_part_of_public_train_or_validation(self):
        public_ids = ({r.observation_id for r in self.fixture.training.observations}
                      | {r.observation_id for r in self.fixture.validation.observations})
        final_ids = {r.observation_id for r in self.fixture.final_heldout.observations}
        self.assertEqual(len(final_ids), 10)
        self.assertFalse(public_ids & final_ids)

    def test_evaluator_rejects_training_and_wrong_split_ids(self):
        train_id = self.fixture.training.observations[0].observation_id
        with self.assertRaisesRegex(ValueError, "unknown or non-target-split"):
            self.fixture.evaluator.evaluate("validation", {train_id: []})

    def test_evaluator_rejects_invalid_spans(self):
        row = self.fixture.validation.observations[0]
        for spans in ([(1,1)], [(-1,2)], [(0,99999)], [(0,"1")]):
            with self.subTest(spans=spans):
                with self.assertRaisesRegex(ValueError, "valid in-range integer pair"):
                    self.fixture.evaluator.evaluate("validation", {row.observation_id: spans})

    def test_validation_empty_predictions_are_zero(self):
        predictions = {r.observation_id: [] for r in self.fixture.validation.observations}
        result = self.fixture.evaluator.evaluate("validation", predictions)
        self.assertEqual(result["exact_span_f1"], 0.0)
        self.assertEqual(result["boundary_f1"], 0.0)
        self.assertEqual(result["unknown_case_count"], 2)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        self.assertNotIn("target_spans", result)

    def test_validation_unknown_metrics_and_false_positive_spans(self):
        records = self.fixture.evaluator._HiddenSegmentation02Evaluator__records
        unknown = next(r for r in records if r.split == "validation" and r.unknown_case)
        known = next(r for r in records if r.split == "validation" and not r.unknown_case)
        result = self.fixture.evaluator.evaluate(
            "validation", {unknown.observation_id: [(0,1)]},
            {unknown.observation_id: True, known.observation_id: True},
        )
        self.assertEqual(result["unknown_tp"], 1)
        self.assertEqual(result["unknown_fp"], 1)
        self.assertEqual(result["unknown_expression_false_positive_spans"], 1)
        self.assertEqual(result["known_case_coverage"], 7)

    def test_validation_worker_returns_aggregate_only_metrics(self):
        predictions = {r.observation_id: [] for r in self.fixture.validation.observations}
        result = evaluate_segmentation02_in_isolated_process(
            self.fixture, "validation", predictions,
        )
        self.assertEqual(result["case_count"], 10)
        self.assertEqual(result["unknown_case_count"], 2)
        self.assertEqual(result["gold_labels_disclosed"], 0)
        for private in ("target_spans","family_id","canary","unknown_case"):
            self.assertNotIn(private, result)

    def test_worker_refuses_to_score_final_heldout_at_this_stage(self):
        with self.assertRaisesRegex(ValueError, "final held-out remains sealed"):
            evaluate_segmentation02_in_isolated_process(self.fixture, "final_heldout", {})

    def test_worker_rejects_final_heldout_ids_when_scoring_validation(self):
        final_id = self.fixture.final_heldout.observations[0].observation_id
        with self.assertRaisesRegex(RuntimeError, "unknown or non-target-split"):
            evaluate_segmentation02_in_isolated_process(
                self.fixture, "validation", {final_id: []},
            )


if __name__ == "__main__":
    unittest.main()
