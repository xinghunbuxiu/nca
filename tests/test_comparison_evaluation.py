import json
from pathlib import Path
import unittest

from nca.comparison_evaluation import (
    ComparisonEvaluationError, score_comparison_benchmark,
)


FIXTURE = Path(__file__).parent / "fixtures" / "claim_comparison_benchmark.json"


class ComparisonEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.benchmark = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.cases = cls.benchmark["cases"]

    def perfect_predictions(self):
        return {
            case["id"]: {
                "relation": case["expected_relation"],
                "evidence_refs": [
                    case["older_evidence_ref"], case["newer_evidence_ref"],
                ],
            }
            for case in self.cases
        }

    def test_perfect_predictions_score_all_metrics_as_one(self):
        result = score_comparison_benchmark(self.cases, self.perfect_predictions())
        self.assertEqual(result["benchmark_size"], 10)
        self.assertEqual(result["correct"], 10)
        self.assertEqual(result["accuracy"], 1.0)
        self.assertEqual(result["macro_f1"], 1.0)
        self.assertEqual(result["evidence_precision"], 1.0)
        self.assertEqual(result["evidence_two_sided_coverage"], 1.0)

    def test_wrong_relation_reduces_accuracy_and_updates_confusion_matrix(self):
        predictions = self.perfect_predictions()
        predictions["CMP-001"]["relation"] = "SUPPORTS"
        result = score_comparison_benchmark(self.cases, predictions)
        self.assertEqual(result["accuracy"], 0.9)
        self.assertEqual(result["confusion_matrix"]["CONTRADICTS"]["SUPPORTS"], 1)
        self.assertEqual(result["per_relation"]["CONTRADICTS"]["fn"], 1)
        self.assertEqual(result["per_relation"]["SUPPORTS"]["fp"], 1)

    def test_unsupported_evidence_reduces_evidence_precision(self):
        predictions = self.perfect_predictions()
        predictions["CMP-001"]["evidence_refs"].append("unrelated-evidence")
        result = score_comparison_benchmark(self.cases, predictions)
        self.assertLess(result["evidence_precision"], 1.0)
        self.assertEqual(result["evidence_two_sided_coverage"], 1.0)

    def test_missing_or_extra_case_predictions_are_rejected(self):
        predictions = self.perfect_predictions()
        predictions.pop("CMP-010")
        with self.assertRaisesRegex(ComparisonEvaluationError, "exactly match"):
            score_comparison_benchmark(self.cases, predictions)

    def test_duplicate_evidence_refs_are_rejected(self):
        predictions = self.perfect_predictions()
        predictions["CMP-001"]["evidence_refs"].append("CMP-001:old")
        with self.assertRaisesRegex(ComparisonEvaluationError, "duplicate"):
            score_comparison_benchmark(self.cases, predictions)

    def test_uncertain_predictions_are_counted_as_abstentions(self):
        predictions = self.perfect_predictions()
        predictions["CMP-001"] = {
            "relation": "UNCERTAIN", "evidence_refs": [],
        }
        result = score_comparison_benchmark(self.cases, predictions)
        self.assertEqual(result["abstention_rate"], 0.1)


if __name__ == "__main__":
    unittest.main()
