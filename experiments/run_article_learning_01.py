"""Controlled article observation experiment; no semantic labels are supplied."""
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation


def main():
    session = ArticleLearningSession(CandidateDiscoveryConfig(
        min_length=2, max_length=5, min_occurrences=2,
        context_window=3, min_distinct_observations=2,
        min_distinct_sources=1, min_distinct_content_hashes=1,
        min_distinct_content_families=1,
    ))
    session.add_article(Observation.create(
        "article-zh-01",
        "模型通过观察学习。模型通过反馈修正。未知内容需要继续验证！",
        "controlled-article-a",
    ))
    session.add_article(Observation.create(
        "article-zh-02",
        "模型通过观察积累经验。模型通过比较发现差异。",
        "controlled-article-b",
    ))
    result = session.analyze()
    target = next(item for item in result.candidates if item.value == "模型通过")
    restored = ArticleLearningSession.restore(session.snapshot())
    assert restored.analyze() == result
    assert target.distinct_articles == 2
    assert all(item.status == "CANDIDATE" for item in result.candidates)
    print({
        "raw_articles": len(result.articles),
        "sentence_units": len(result.sentences),
        "surface_candidates": len(result.candidates),
        "target_candidate": target.value,
        "target_occurrences": target.occurrence_count,
        "target_distinct_articles": target.distinct_articles,
        "checkpoint_replay_equal": True,
        "semantic_understanding_claimed": False,
        "truth_verified": False,
    })


if __name__ == "__main__":
    main()
