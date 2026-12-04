"""Controlled research-question generation; no semantic answer is supplied."""
from nca.article_context import analyze_article_contexts
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation
from nca.question_generation import ResearchQuestionLedger, generate_research_questions


def main():
    session = ArticleLearningSession(CandidateDiscoveryConfig(
        min_length=2, max_length=2, min_occurrences=2,
        context_window=2, min_distinct_observations=2,
        min_distinct_sources=1, min_distinct_content_hashes=1,
        min_distinct_content_families=1,
    ))
    session.add_article(Observation.create(
        "fruit-article", "我吃苹果。苹果很甜。", "source-fruit"
    ))
    session.add_article(Observation.create(
        "company-article", "苹果公司。苹果手机。", "source-company"
    ))
    variations = analyze_article_contexts(session.analyze())
    questions = generate_research_questions(variations)
    ledger = ResearchQuestionLedger(questions)
    restored = ResearchQuestionLedger.restore(ledger.snapshot())
    target = next(item for item in restored.questions if item.candidate_value == "苹果")
    assert target.answer_status == "UNANSWERED"
    assert target.answer == ""
    assert target.evidence_status == "OBSERVATION_ONLY"
    assert set(target.source_ids) == {"source-fruit", "source-company"}
    print({
        "generated_questions": len(questions),
        "target_candidate": target.candidate_value,
        "target_context_groups": len(target.context_ids),
        "target_articles": len(target.article_ids),
        "target_sources": len(target.source_ids),
        "answer_status": target.answer_status,
        "semantic_answer_generated": False,
        "checkpoint_replay_equal": restored.snapshot() == ledger.snapshot(),
    })


if __name__ == "__main__":
    main()
