import json
from pathlib import Path
import unittest

from nca.article_evaluation import ArticleEvaluationError, FRAME_FIELDS, score_article_interpretation


FIXTURE = Path(__file__).parent / "fixtures" / "article_interpretation_benchmark.json"


class ArticleEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.benchmark = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.cases = cls.benchmark["cases"]

    def perfect_predictions(self):
        return {
            case["id"]: {
                "abstained": False,
                "frame": case["expected_frame"].copy(),
                "evidence_start": case["evidence_start"],
                "evidence_end": case["evidence_end"],
            }
            for case in self.cases
        }

    def test_perfect_predictions_score_one_with_full_coverage(self):
        result = score_article_interpretation(self.cases, self.perfect_predictions())
        self.assertEqual(result["benchmark_size"], 6)
        self.assertEqual(result["coverage"], 1.0)
        self.assertEqual(result["frame_field_accuracy"], 1.0)
        self.assertEqual(result["exact_frame_accuracy_on_attempted"], 1.0)
        self.assertEqual(result["exact_evidence_match_rate_on_attempted"], 1.0)

    def test_negation_error_is_visible_in_field_and_exact_frame_scores(self):
        predictions = self.perfect_predictions()
        predictions["ART-001"]["frame"]["polarity"] = "POSITIVE"
        result = score_article_interpretation(self.cases, predictions)
        self.assertLess(result["per_field_accuracy"]["polarity"], 1.0)
        self.assertLess(result["exact_frame_accuracy_on_attempted"], 1.0)

    def test_scope_error_is_not_hidden_by_other_correct_fields(self):
        predictions = self.perfect_predictions()
        predictions["ART-003"]["frame"]["population_scope"] = "所有人"
        result = score_article_interpretation(self.cases, predictions)
        self.assertLess(result["per_field_accuracy"]["population_scope"], 1.0)

    def test_wrong_evidence_offset_reduces_exact_evidence_score(self):
        predictions = self.perfect_predictions()
        predictions["ART-002"]["evidence_start"] += 1
        result = score_article_interpretation(self.cases, predictions)
        self.assertLess(result["exact_evidence_match_rate_on_attempted"], 1.0)

    def test_abstention_is_reported_separately_from_accuracy(self):
        predictions = self.perfect_predictions()
        predictions["ART-006"] = {
            "abstained": True, "frame": None,
            "evidence_start": None, "evidence_end": None,
        }
        result = score_article_interpretation(self.cases, predictions)
        self.assertAlmostEqual(result["coverage"], 5 / 6)
        self.assertAlmostEqual(result["abstention_rate"], 1 / 6)
        self.assertEqual(result["exact_frame_accuracy_on_attempted"], 1.0)


    def test_abstention_lowers_all_case_score_and_is_visible_by_phenomenon(self):
        predictions = self.perfect_predictions()
        predictions["ART-005"] = {
            "abstained": True, "frame": None,
            "evidence_start": None, "evidence_end": None,
        }
        result = score_article_interpretation(self.cases, predictions)
        self.assertEqual(result["exact_frame_accuracy_over_all_cases"], 5 / 6)
        self.assertEqual(result["exact_evidence_match_rate_over_all_cases"], 5 / 6)
        causal = result["per_phenomenon"]["causality"]
        self.assertEqual(causal["coverage"], 0.0)
        self.assertEqual(causal["exact_frame_accuracy_over_all_cases"], 0.0)

    def test_per_phenomenon_breakdown_reports_population_scope(self):
        result = score_article_interpretation(self.cases, self.perfect_predictions())
        self.assertEqual(result["per_phenomenon"]["population_scope"]["total"], 1)
        self.assertEqual(result["per_phenomenon"]["population_scope"]["exact_frame_accuracy_on_attempted"], 1.0)

    def test_abstention_cannot_smuggle_a_prediction(self):
        predictions = self.perfect_predictions()
        predictions["ART-006"] = {
            "abstained": True, "frame": self.cases[-1]["expected_frame"],
            "evidence_start": None, "evidence_end": None,
        }
        with self.assertRaisesRegex(ArticleEvaluationError, "must not include"):
            score_article_interpretation(self.cases, predictions)

    def test_gold_evidence_must_match_source(self):
        cases = [dict(case) for case in self.cases]
        cases[0]["quote"] = "not the source"
        with self.assertRaisesRegex(ArticleEvaluationError, "does not match source"):
            score_article_interpretation(cases, self.perfect_predictions())

    def test_prediction_case_set_must_be_exact(self):
        predictions = self.perfect_predictions()
        predictions.pop("ART-006")
        with self.assertRaisesRegex(ArticleEvaluationError, "exactly match"):
            score_article_interpretation(self.cases, predictions)


if __name__ == "__main__":
    unittest.main()
