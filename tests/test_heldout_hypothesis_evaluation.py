import unittest

from nca.article_learning import ArticleLearningSession
from nca.cognition import Observation
from nca.question_generation import generate_research_questions
from nca.structural_hypothesis_generation import generate_structural_hypotheses
from nca.heldout_hypothesis_evaluation import evaluate_structural_hypotheses_on_heldout


class HeldoutHypothesisEvaluationTests(unittest.TestCase):
    def setUp(self):
        session = ArticleLearningSession()
        session.add_article(Observation("train-1", "甲苹果乙，甲苹果乙。", "train-source-1"))
        session.add_article(Observation("train-2", "丙苹果丁，丙苹果丁。", "train-source-2"))
        analysis = session.analyze()
        candidate = next(item for item in analysis.candidates if item.value == "苹果")
        questions = generate_research_questions(candidate, analysis)
        self.question = next(item for item in questions if item.question_kind == "CROSS_SOURCE_CONTEXT_REPLICATION")
        self.hypotheses = generate_structural_hypotheses(self.question)

    def test_matching_heldout_supports_scoped_hypothesis(self):
        heldout = [Observation("held-1", "甲苹果乙。", "held-source-1")]
        result = evaluate_structural_hypotheses_on_heldout(self.hypotheses, heldout)
        self.assertTrue(any(item.status == "SUPPORTS" for item in result.hypothesis_results))
        self.assertFalse(result.truth_verified)

    def test_mismatch_challenges_hypothesis(self):
        heldout = [Observation("held-2", "甲苹果戊。", "held-source-2")]
        result = evaluate_structural_hypotheses_on_heldout(self.hypotheses, heldout)
        self.assertTrue(any(item.status in {"CHALLENGES", "MIXED_SUPPORT_AND_CHALLENGE"} for item in result.hypothesis_results))

    def test_absent_anchor_is_unknown(self):
        heldout = [Observation("held-3", "没有目标片段。", "held-source-3")]
        result = evaluate_structural_hypotheses_on_heldout(self.hypotheses, heldout)
        self.assertTrue(all(item.status == "UNKNOWN" for item in result.hypothesis_results))

    def test_heldout_mutation_cannot_change_training_hypotheses(self):
        before = self.hypotheses
        _ = evaluate_structural_hypotheses_on_heldout(
            before, [Observation("held-4", "完全不同。", "held-source-4")]
        )
        after = generate_structural_hypotheses(self.question)
        self.assertEqual(before, after)

    def test_duplicate_heldout_ids_rejected(self):
        obs = Observation("same", "甲苹果乙。", "held-source")
        with self.assertRaises(ValueError):
            evaluate_structural_hypotheses_on_heldout(self.hypotheses, [obs, obs])

    def test_baseline_is_reported_separately(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses, [Observation("held-5", "甲苹果乙。丙苹果丁。", "held-source-5")]
        )
        self.assertTrue(result.baselines)
        self.assertTrue(all(0 <= item.accuracy <= 1 for item in result.baselines))


if __name__ == "__main__":
    unittest.main()
