import unittest

from nca.article_learning import ArticleLearningSession
from nca.article_context import analyze_article_contexts
from nca.cognition import Observation
from nca.question_generation import generate_research_questions
from nca.structural_hypothesis_generation import generate_structural_hypotheses
from nca.heldout_hypothesis_evaluation import evaluate_structural_hypotheses_on_heldout


class HeldoutHypothesisEvaluationTests(unittest.TestCase):
    def setUp(self):
        session = ArticleLearningSession()
        session.add_article(Observation.create("train-1", "甲苹果乙。甲苹果乙。", "train-source-1"))
        session.add_article(Observation.create("train-2", "丙苹果丁。丙苹果丁。", "train-source-2"))
        analysis = session.analyze()
        variations = analyze_article_contexts(analysis)
        question = next(item for item in generate_research_questions(variations) if item.candidate_value == "苹果")
        self.hypotheses = generate_structural_hypotheses(question)

    def test_matching_heldout_supports_scoped_hypothesis(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses, [Observation.create("held-1", "甲苹果乙。", "held-source-1")]
        )
        self.assertTrue(any(item.status == "SUPPORTS" for item in result.hypothesis_results))
        self.assertFalse(result.truth_verified)

    def test_mismatch_challenges_hypothesis(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses, [Observation.create("held-2", "甲苹果戊。", "held-source-2")]
        )
        self.assertTrue(any(item.status in {"CHALLENGES", "MIXED_SUPPORT_AND_CHALLENGE"} for item in result.hypothesis_results))

    def test_absent_anchor_is_unknown(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses, [Observation.create("held-3", "没有相关目标。", "held-source-3")]
        )
        self.assertTrue(all(item.status == "UNKNOWN" for item in result.hypothesis_results))

    def test_heldout_mutation_cannot_change_training_hypotheses(self):
        before = self.hypotheses
        _ = evaluate_structural_hypotheses_on_heldout(
            before, [Observation.create("held-4", "完全不同。", "held-source-4")]
        )
        self.assertEqual(before, self.hypotheses)

    def test_duplicate_heldout_ids_rejected(self):
        obs = Observation.create("same", "甲苹果乙。", "held-source")
        with self.assertRaises(ValueError):
            evaluate_structural_hypotheses_on_heldout(self.hypotheses, [obs, obs])

    def test_training_source_overlap_rejected(self):
        obs = Observation.create("held-overlap", "甲苹果乙。", "train-source-1")
        with self.assertRaises(ValueError):
            evaluate_structural_hypotheses_on_heldout(self.hypotheses, [obs])

    def test_baseline_is_training_derived_not_heldout_derived(self):
        first = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses,
            [Observation.create("held-base-a", "甲苹果乙。", "held-source-base-a")]
        )
        second = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses,
            [Observation.create("held-base-b", "丙苹果戊。", "held-source-base-b")]
        )
        first_map = {item.rule_kind: item.majority_outcome for item in first.baselines}
        second_map = {item.rule_kind: item.majority_outcome for item in second.baselines}
        self.assertEqual(first_map, second_map)
        self.assertEqual(first_map, dict(self.hypotheses.training_majority_outcomes))

    def test_baseline_is_reported_separately(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses,
            [Observation.create("held-5", "甲苹果乙。丙苹果丁。", "held-source-5")]
        )
        self.assertTrue(result.baselines)
        self.assertTrue(all(0 <= item.accuracy <= 1 for item in result.baselines))


if __name__ == "__main__":
    unittest.main()
