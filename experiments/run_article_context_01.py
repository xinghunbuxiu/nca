"""Controlled context-variation experiment; no sense labels are supplied."""
from nca.article_context import analyze_candidate_context, compare_context_variation
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation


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
    before_result = session.analyze()
    before_candidate = next(item for item in before_result.candidates if item.value == "苹果")
    before = analyze_candidate_context(before_candidate)

    session.add_article(Observation.create(
        "new-article", "切开苹果。苹果成熟。", "source-new"
    ))
    after_result = session.analyze()
    after_candidate = next(item for item in after_result.candidates if item.value == "苹果")
    after = analyze_candidate_context(after_candidate)
    delta = compare_context_variation(before, after)

    assert before.occurrence_count == 4
    assert after.occurrence_count == 6
    assert len(delta.added_context_ids) > 0
    assert delta.removed_context_ids == ()
    assert after.interpretation == "UNDETERMINED"
    print({
        "surface_form": "苹果",
        "occurrences_before": before.occurrence_count,
        "occurrences_after": after.occurrence_count,
        "context_groups_before": before.context_group_count,
        "context_groups_after": after.context_group_count,
        "new_context_groups": len(delta.added_context_ids),
        "removed_context_groups": len(delta.removed_context_ids),
        "meaning_inferred": False,
        "truth_verified": False,
    })


if __name__ == "__main__":
    main()
