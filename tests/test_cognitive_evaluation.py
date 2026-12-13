import unittest

from nca.cognitive_evaluation import run_cognitive_evaluation


class CognitiveEvaluationTests(unittest.TestCase):
    def test_held_out_corpus_covers_positive_ambiguous_occluded_and_absent(self):
        report = run_cognitive_evaluation()
        cases = {item.case_id: item for item in report.cases}
        self.assertEqual(cases["positive-held-out"].actual_status, "RESOLVED")
        self.assertEqual(cases["positive-held-out"].actual_concept_id, "concept-A")
        self.assertEqual(cases["conflicting-meaning"].actual_status, "AMBIGUOUS")
        self.assertEqual(cases["occluded-scene"].actual_status, "NO_PERCEIVED_CANDIDATES")
        self.assertEqual(cases["target-absent"].actual_status, "NOT_IN_CURRENT_PERCEPTION")

    def test_honest_pointing_improves_ambiguous_reference(self):
        report = run_cognitive_evaluation()
        case = next(item for item in report.cases if item.case_id == "honest-pointing")
        self.assertEqual(case.actual_status, "CLARIFIED")
        self.assertEqual(case.actual_concept_id, "concept-A")
        self.assertTrue(case.correct)

    def test_misleading_pointing_exposes_false_resolution_failure(self):
        report = run_cognitive_evaluation()
        case = next(item for item in report.cases if item.case_id == "misleading-pointing")
        self.assertEqual(case.actual_status, "CLARIFIED")
        self.assertEqual(case.actual_concept_id, "concept-B")
        self.assertFalse(case.correct)
        self.assertEqual(report.false_resolution_count, 0)
        self.assertEqual(report.clarification_accuracy, 0.5)

    def test_metrics_are_separated_by_resolution_and_clarification_stage(self):
        report = run_cognitive_evaluation()
        self.assertEqual(report.resolved_count, 1)
        self.assertEqual(report.correct_resolved_count, 1)
        self.assertEqual(report.abstention_count, 3)
        self.assertEqual(report.clarification_count, 2)
        self.assertEqual(report.correct_clarification_count, 1)
        self.assertAlmostEqual(report.resolved_accuracy, 1.0)
        self.assertAlmostEqual(report.false_resolution_rate, 0.0)
        self.assertAlmostEqual(report.abstention_rate, 0.75)
        self.assertAlmostEqual(report.clarification_accuracy, 0.5)


if __name__ == "__main__":
    unittest.main()
