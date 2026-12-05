import unittest
from nca.active_testing import TestProposal
from nca.article_context import analyze_article_contexts
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation
from nca.hypotheses import Hypothesis
from nca.question_generation import generate_research_questions
from nca.question_hypothesis_bridge import build_question_hypothesis_plan

class QuestionHypothesisBridgeTests(unittest.TestCase):
    def setUp(self):
        session = ArticleLearningSession(CandidateDiscoveryConfig(
            min_length=2, max_length=2, min_occurrences=2, context_window=2,
            min_distinct_observations=2, min_distinct_sources=1,
            min_distinct_content_hashes=1, min_distinct_content_families=1))
        session.add_article(Observation.create("fruit-a", "我吃苹果。苹果很甜。", "source-fruit"))
        session.add_article(Observation.create("company-a", "苹果公司。苹果手机。", "source-company"))
        variations = analyze_article_contexts(session.analyze())
        self.question = next(x for x in generate_research_questions(variations) if x.candidate_value == "苹果")
        scope = "one exact context signature in one bounded caller-supplied batch"
        self.hypotheses = (
            Hypothesis("h-seen", self.question.question_id, "signature occurs in supplied batch", "OBSERVED", scope),
            Hypothesis("h-missing", self.question.question_id, "signature is not observed in supplied batch", "NOT_OBSERVED", scope),
        )

    def test_links_question_and_ranks_only_discriminating_proposal(self):
        proposals = (
            TestProposal("batch-a", self.question.question_id, (("h-seen", "OBSERVED"), ("h-missing", "NOT_OBSERVED"))),
            TestProposal("batch-b", self.question.question_id, (("h-seen", "SAME"), ("h-missing", "SAME"))),
        )
        plan = build_question_hypothesis_plan(self.question, self.hypotheses, proposals)
        self.assertEqual(plan.question_id, self.question.question_id)
        self.assertEqual(plan.context_ids, self.question.context_ids)
        self.assertEqual(plan.source_ids, self.question.source_ids)
        self.assertEqual([x.test_id for x in plan.ranked_tests], ["batch-a"])
        self.assertEqual(plan.automation_boundary, "CALLER_SUPPLIED_HYPOTHESES_AND_PREDICTIONS")
        self.assertEqual(plan.interpretation, "PLANNING_ONLY")
        self.assertEqual(self.question.answer_status, "UNANSWERED")

    def test_wrong_question_is_rejected(self):
        wrong = Hypothesis("h-wrong", "other-question", "claim", "outcome", "scope")
        with self.assertRaisesRegex(ValueError, "different research question"):
            build_question_hypothesis_plan(self.question, (self.hypotheses[0], wrong), ())

    def test_one_hypothesis_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least two"):
            build_question_hypothesis_plan(self.question, self.hypotheses[:1], ())

    def test_missing_prediction_is_rejected(self):
        proposal = TestProposal("incomplete", self.question.question_id, (
            ("h-seen", "OBSERVED"), ("h-unknown", "NOT_OBSERVED")))
        with self.assertRaisesRegex(ValueError, "every hypothesis"):
            build_question_hypothesis_plan(self.question, self.hypotheses, (proposal,))

    def test_no_discriminating_test_returns_empty_ranking(self):
        proposal = TestProposal("same", self.question.question_id, (("h-seen", "SAME"), ("h-missing", "SAME")))
        plan = build_question_hypothesis_plan(self.question, self.hypotheses, (proposal,))
        self.assertEqual(plan.ranked_tests, ())

    def test_used_test_is_not_recommended_again(self):
        proposal = TestProposal("used", self.question.question_id, (("h-seen", "OBSERVED"), ("h-missing", "NOT_OBSERVED")))
        plan = build_question_hypothesis_plan(self.question, self.hypotheses, (proposal,), ("used",))
        self.assertEqual(plan.ranked_tests, ())

if __name__ == "__main__":
    unittest.main()
