"""Controlled adapter test; all claims and predictions are caller supplied."""
from nca.active_testing import TestProposal
from nca.article_context import analyze_article_contexts
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation
from nca.hypotheses import Hypothesis
from nca.question_generation import generate_research_questions
from nca.question_hypothesis_bridge import build_question_hypothesis_plan

def main():
    session = ArticleLearningSession(CandidateDiscoveryConfig(
        min_length=2, max_length=2, min_occurrences=2, context_window=2,
        min_distinct_observations=2, min_distinct_sources=1,
        min_distinct_content_hashes=1, min_distinct_content_families=1))
    session.add_article(Observation.create("fruit-a", "我吃苹果。苹果很甜。", "source-fruit"))
    session.add_article(Observation.create("company-a", "苹果公司。苹果手机。", "source-company"))
    variations = analyze_article_contexts(session.analyze())
    question = next(x for x in generate_research_questions(variations) if x.candidate_value == "苹果")
    scope = "one exact context signature in one bounded caller-supplied batch"
    hypotheses = (
        Hypothesis("h-seen", question.question_id, "signature occurs in supplied batch", "OBSERVED", scope),
        Hypothesis("h-missing", question.question_id, "signature is not observed in supplied batch", "NOT_OBSERVED", scope))
    proposals = (
        TestProposal("batch-01", question.question_id, (("h-seen", "OBSERVED"), ("h-missing", "NOT_OBSERVED"))),
        TestProposal("batch-02", question.question_id, (("h-seen", "SAME"), ("h-missing", "SAME"))))
    plan = build_question_hypothesis_plan(question, hypotheses, proposals)
    assert [x.test_id for x in plan.ranked_tests] == ["batch-01"]
    assert plan.interpretation == "PLANNING_ONLY" and question.answer_status == "UNANSWERED"
    print({"candidate": question.candidate_value, "question_id": plan.question_id,
           "caller_supplied_hypotheses": len(plan.hypothesis_ids),
           "caller_supplied_test_proposals": len(plan.proposal_ids),
           "ranked_tests": [x.test_id for x in plan.ranked_tests],
           "nca_generated_hypotheses": False, "nca_generated_predictions": False,
           "test_executed": False, "semantic_conclusion": False})

if __name__ == "__main__":
    main()
