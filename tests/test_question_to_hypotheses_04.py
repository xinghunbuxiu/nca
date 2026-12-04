import unittest

from nca.article_learning import ArticleLearningSession
from nca.article_context import analyze_article_contexts
from nca.cognition import Observation
from nca.question_generation import generate_research_questions
from nca.structural_hypothesis_generation import generate_structural_hypotheses
from nca.heldout_hypothesis_evaluation import evaluate_structural_hypotheses_on_heldout


def build_training_hypotheses():
    session = ArticleLearningSession()
    session.add_article(Observation.create("train-a", "甲苹果乙。", "train-source-a"))
    session.add_article(Observation.create("train-b", "丙苹果丁。", "train-source-b"))
    variations = analyze_article_contexts(session.analyze())
    question = next(item for item in generate_research_questions(variations)
                    if item.candidate_value == "苹果")
    return generate_structural_hypotheses(question)


class CrossExpressionRobustnessTests(unittest.TestCase):
    def setUp(self):
        self.hypotheses = build_training_hypotheses()

    def test_exact_surface_replication_is_observable(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses,
            [Observation.create("exact", "甲苹果乙。", "heldout-exact")]
        )
        self.assertTrue(any(item.status == "SUPPORTS" for item in result.hypothesis_results))

    def test_punctuation_change_is_not_misreported_as_semantic_challenge(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses,
            [Observation.create("punct", "甲，苹果，乙。", "heldout-punct")]
        )
        self.assertTrue(all(item.status == "UNKNOWN" for item in result.hypothesis_results))

    def test_spacing_change_exposes_exact_anchor_limit(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses,
            [Observation.create("space", "甲 苹果 乙。", "heldout-space")]
        )
        self.assertTrue(all(item.status == "UNKNOWN" for item in result.hypothesis_results))

    def test_added_modifier_challenges_only_the_still_matching_opposite_anchor(self):
        result = evaluate_structural_hypotheses_on_heldout(
            self.hypotheses,
            [Observation.create("modifier", "甲的苹果乙。", "heldout-modifier")]
        )
        statuses = [item.status for item in result.hypothesis_results]
        self.assertIn("CHALLENGES", statuses)
        self.assertIn("UNKNOWN", statuses)
        self.assertNotIn("SUPPORTS", statuses)

    def test_evaluation_does_not_mutate_frozen_hypothesis_set(self):
        before = self.hypotheses
        evaluate_structural_hypotheses_on_heldout(
            before,
            [Observation.create("variant", "甲，苹果，乙。", "heldout-variant")]
        )
        self.assertEqual(before, self.hypotheses)


if __name__ == "__main__":
    unittest.main()
