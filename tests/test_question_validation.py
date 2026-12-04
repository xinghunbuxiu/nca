import unittest

from nca.article_context import analyze_article_contexts
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation
from nca.question_generation import generate_research_questions
from nca.question_validation import check_question_against_new_material


class QuestionValidationTests(unittest.TestCase):
    def setUp(self):
        self.session = ArticleLearningSession(CandidateDiscoveryConfig(
            min_length=2, max_length=2, min_occurrences=2,
            context_window=2, min_distinct_observations=2,
            min_distinct_sources=1, min_distinct_content_hashes=1,
            min_distinct_content_families=1,
        ))
        self.session.add_article(Observation.create(
            "fruit-a", "我吃苹果。苹果很甜。", "source-fruit"
        ))
        self.session.add_article(Observation.create(
            "company-a", "苹果公司。苹果手机。", "source-company"
        ))
        variations = analyze_article_contexts(self.session.analyze())
        self.question = next(
            item for item in generate_research_questions(variations)
            if item.candidate_value == "苹果"
        )

    def test_matching_context_in_new_source_is_replication(self):
        result = check_question_against_new_material(
            self.question,
            [Observation.create("new-fruit", "我吃苹果。", "source-new-fruit")],
            context_window=2,
        )
        matching = [
            item for item in result.context_checks
            if item.status == "REPLICATED_IN_NEW_SOURCE"
        ]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0].matched_source_ids, ("source-new-fruit",))
        self.assertEqual(result.interpretation, "OBSERVATION_ONLY")
        self.assertFalse(result.absence_means_false)

    def test_same_source_reobservation_is_not_independent_replication(self):
        result = check_question_against_new_material(
            self.question,
            [Observation.create("same-source-new", "我吃苹果。", "source-fruit")],
            context_window=2,
        )
        matching = [item for item in result.context_checks if item.status == "SAME_SOURCE_ONLY"]
        self.assertEqual(len(matching), 1)

    def test_absent_context_is_unknown_not_counterevidence(self):
        result = check_question_against_new_material(
            self.question,
            [Observation.create("unrelated-context", "苹果在树上。", "source-new")],
            context_window=2,
        )
        self.assertTrue(all(
            item.status == "NOT_OBSERVED" for item in result.context_checks
        ))
        self.assertFalse(result.absence_means_false)

    def test_novel_context_is_preserved_without_meaning_claim(self):
        result = check_question_against_new_material(
            self.question,
            [Observation.create("novel-context", "我买苹果。", "source-new")],
            context_window=2,
        )
        self.assertIn(("我买", "。"), result.new_context_signatures)
        self.assertEqual(result.interpretation, "OBSERVATION_ONLY")

    def test_duplicate_observation_ids_rejected(self):
        item = Observation.create("duplicate", "我吃苹果。", "source-a")
        with self.assertRaisesRegex(ValueError, "duplicate observation_id"):
            check_question_against_new_material(
                self.question, [item, item], context_window=2
            )

    def test_negative_context_window_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            check_question_against_new_material(self.question, [], -1)


if __name__ == "__main__":
    unittest.main()
