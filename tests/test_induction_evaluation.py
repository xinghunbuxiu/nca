import unittest

from nca.induction import InputOutputExample, induce_candidate_rules
from nca.induction_evaluation import EvaluationCase, evaluate_rule_set


class InductionEvaluationTests(unittest.TestCase):
    def test_partial_rule_coverage_is_reported_not_guessed(self):
        rules = induce_candidate_rules((
            InputOutputExample(2, "A"),
            InputOutputExample(4, "A"),
        ), max_modulus=3)
        result = evaluate_rule_set(rules, (EvaluationCase(3, "B"),))
        self.assertGreater(result.candidate_count, 0)
        self.assertEqual(result.covered_rule_predictions, 0)
        self.assertEqual(result.coverage, 0.0)
        self.assertEqual(result.accuracy_when_covered, 0.0)
        self.assertTrue(all(value is None for _, value in result.cases[0].predictions))

    def test_out_of_grammar_output_exposes_confident_wrong_predictions(self):
        rules = induce_candidate_rules((
            InputOutputExample(1, "B"),
            InputOutputExample(2, "A"),
            InputOutputExample(4, "A"),
        ), max_modulus=2)
        result = evaluate_rule_set(rules, (EvaluationCase(3, "C"),))
        self.assertEqual(result.coverage, 1.0)
        self.assertEqual(result.correct_rule_predictions, 0)
        self.assertEqual(result.accuracy_when_covered, 0.0)

    def test_noisy_label_can_eliminate_all_candidates_in_small_grammar(self):
        clean = induce_candidate_rules((
            InputOutputExample(1, "B"),
            InputOutputExample(2, "A"),
            InputOutputExample(4, "A"),
        ), max_modulus=2)
        noisy = induce_candidate_rules((
            InputOutputExample(1, "B"),
            InputOutputExample(2, "A"),
            InputOutputExample(4, "B"),
        ), max_modulus=2)
        self.assertEqual(len(clean), 2)
        self.assertEqual(noisy, ())

    def test_metrics_are_aggregated_over_rule_case_pairs(self):
        rules = induce_candidate_rules((
            InputOutputExample(1, "B"),
            InputOutputExample(2, "A"),
            InputOutputExample(4, "A"),
        ), max_modulus=2)
        result = evaluate_rule_set(rules, (
            EvaluationCase(3, "B"),
            EvaluationCase(5, "B"),
        ))
        self.assertEqual(result.total_rule_predictions, 4)
        self.assertEqual(result.covered_rule_predictions, 4)
        self.assertEqual(result.correct_rule_predictions, 2)
        self.assertEqual(result.coverage, 1.0)
        self.assertEqual(result.accuracy_when_covered, 0.5)

    def test_duplicate_rule_ids_and_invalid_cases_rejected(self):
        rules = induce_candidate_rules((
            InputOutputExample(1, "B"),
            InputOutputExample(2, "A"),
            InputOutputExample(4, "A"),
        ), max_modulus=2)
        with self.assertRaises(ValueError):
            evaluate_rule_set((rules[0], rules[0]), ())
        with self.assertRaises(ValueError):
            evaluate_rule_set(rules, (EvaluationCase(3, ""),))


if __name__ == "__main__":
    unittest.main()
