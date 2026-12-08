"""Controlled new-material check; absence is not treated as falsification."""
from nca.article_context import analyze_article_contexts
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation
from nca.question_generation import generate_research_questions
from nca.question_validation import check_question_against_new_material


def main():
    config = CandidateDiscoveryConfig(
        min_length=2, max_length=2, min_occurrences=2,
        context_window=2, min_distinct_observations=2,
        min_distinct_sources=1, min_distinct_content_hashes=1,
        min_distinct_content_families=1,
    )
    baseline = ArticleLearningSession(config)
    baseline.add_article(Observation.create(
        "fruit-a", "我吃苹果。苹果很甜。", "source-fruit"
    ))
    baseline.add_article(Observation.create(
        "company-a", "苹果公司。苹果手机。", "source-company"
    ))
    variations = analyze_article_contexts(baseline.analyze())
    question = next(
        item for item in generate_research_questions(variations)
        if item.candidate_value == "苹果"
    )

    new_material = [
        Observation.create("replication", "我吃苹果。", "source-new"),
        Observation.create("novel", "我买苹果。", "source-new-2"),
    ]
    result = check_question_against_new_material(
        question, new_material, context_window=2
    )
    replicated = sum(
        item.status == "REPLICATED_IN_NEW_SOURCE"
        for item in result.context_checks
    )
    not_observed = sum(
        item.status == "NOT_OBSERVED"
        for item in result.context_checks
    )
    assert replicated == 1
    assert not_observed > 0
    assert ("我买", "。") in result.new_context_signatures
    assert result.absence_means_false is False
    print({
        "question_candidate": question.candidate_value,
        "baseline_contexts": len(question.context_ids),
        "replicated_in_new_source": replicated,
        "not_observed_not_falsified": not_observed,
        "novel_contexts": len(result.new_context_signatures),
        "semantic_conclusion": False,
        "absence_treated_as_false": False,
    })


if __name__ == "__main__":
    main()
