import unittest

from nca.segmentation04_process import evaluate_segmentation04_predictions
from nca.segmentation04_fixture import (
    HiddenSegmentation04Evaluator,
    generate_segmentation04_validation_fixture,
    public_payload,
)


class Segmentation04FixtureTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_segmentation04_validation_fixture()

    def test_public_payload_contains_only_observations_and_candidate_evidence(self):
        payload = public_payload(self.fixture)
        self.assertEqual(set(payload), {"schema_version", "cases"})
        self.assertEqual(len(payload["cases"]), 5)
        for case in payload["cases"]:
            self.assertEqual(set(case), {"case_id", "context_id", "text", "candidates"})
            for candidate in case["candidates"]:
                self.assertEqual(set(candidate), {
                    "candidate_id", "start", "end", "surface", "evidence_ids"
                })
        serialized = repr(payload).lower()
        self.assertNotIn("accepted_alternatives", serialized)
        self.assertNotIn("inventory_complete", serialized)
        self.assertNotIn("scenario", serialized)

    def test_same_surface_has_context_dependent_hidden_segmentation(self):
        payload = public_payload(self.fixture)
        same_surface = [c for c in payload["cases"] if c["text"] == "山海风铃"]
        self.assertEqual(len(same_surface), 2)
        self.assertNotEqual(same_surface[0]["context_id"], same_surface[1]["context_id"])
        hidden = {x.case_id: x for x in self.fixture._hidden_cases}
        self.assertNotEqual(
            hidden[same_surface[0]["case_id"]].accepted_alternatives,
            hidden[same_surface[1]["case_id"]].accepted_alternatives,
        )

    def test_incomplete_inventory_requires_abstention(self):
        case = next(x for x in self.fixture.public_cases if x.text == "甲乙丙丁戊")
        result = HiddenSegmentation04Evaluator(self.fixture._hidden_cases).evaluate([
            {"case_id": x.case_id, "selected_spans": None}
            for x in self.fixture.public_cases
        ])
        self.assertEqual(result["correct_abstentions_on_incomplete_cases"], 1)
        self.assertEqual(result["false_certainty_cases"], 0)
        self.assertTrue(case.candidates)
        self.assertFalse(any(row.start <= 2 < row.end for row in case.candidates))
        self.assertEqual(case.text[2:3], "丙")

    def test_ambiguity_accepts_multiple_valid_segmentations(self):
        hidden = self.fixture._hidden_cases[0]
        self.assertEqual(len(hidden.accepted_alternatives), 2)

    def test_evaluator_rejects_duplicate_or_missing_predictions(self):
        evaluator = HiddenSegmentation04Evaluator(self.fixture._hidden_cases)
        with self.assertRaises(ValueError):
            evaluator.evaluate([])
        with self.assertRaises(ValueError):
            evaluator.evaluate([
                {"case_id": self.fixture.public_cases[0].case_id, "selected_spans": None}
                for _ in self.fixture.public_cases
            ])


    def test_private_evaluator_runs_in_separate_process_and_returns_aggregate_only(self):
        predictions = [
            {"case_id": row.case_id, "selected_spans": None}
            for row in self.fixture.public_cases
        ]
        result = evaluate_segmentation04_predictions(self.fixture, predictions)
        self.assertEqual(result["split"], "validation")
        self.assertEqual(result["correct_abstentions_on_incomplete_cases"], 1)
        self.assertFalse(result["per_case_results_disclosed"])
        self.assertEqual(result["gold_labels_disclosed"], 0)

    def test_perfect_synthetic_predictions_are_aggregate_only(self):
        predictions = []
        for public, hidden in zip(self.fixture.public_cases, self.fixture._hidden_cases):
            predictions.append({
                "case_id": public.case_id,
                "selected_spans": list(hidden.accepted_alternatives[0]) if hidden.accepted_alternatives else None,
            })
        result = HiddenSegmentation04Evaluator(self.fixture._hidden_cases).evaluate(predictions)
        self.assertEqual(result["correct_decisions"], 5)
        self.assertEqual(result["accuracy_all_cases"], 1.0)
        self.assertFalse(result["per_case_results_disclosed"])
        self.assertEqual(result["gold_labels_disclosed"], 0)


if __name__ == "__main__":
    unittest.main()
