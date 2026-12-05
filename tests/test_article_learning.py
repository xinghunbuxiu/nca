import copy
import unittest

from nca.article_learning import ArticleLearningSession, split_article
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation


class ArticleLearningTests(unittest.TestCase):
    def setUp(self):
        self.config = CandidateDiscoveryConfig(
            min_length=2, max_length=5, min_occurrences=2,
            context_window=3, min_distinct_observations=2,
            min_distinct_sources=1, min_distinct_content_hashes=1,
            min_distinct_content_families=1,
        )
        self.article = Observation.create(
            "article-1",
            "模型通过观察学习。\n模型通过反馈修正。\n未知内容需要继续验证！",
            "source-a",
        )

    def test_sentence_spans_reconstruct_exact_original_slices(self):
        units = split_article(self.article)
        self.assertEqual(len(units), 3)
        for unit in units:
            self.assertEqual(
                self.article.content[unit.start:unit.end], unit.content
            )

    def test_basic_latin_periods_split_sentences(self):
        article = Observation.create(
            "english-article", "Models learn from examples. Models learn from feedback.",
            "source-en",
        )
        units = split_article(article)
        self.assertEqual([unit.content for unit in units], [
            "Models learn from examples.", "Models learn from feedback."
        ])

    def test_repeated_surface_candidates_keep_article_offsets_and_context(self):
        session = ArticleLearningSession(self.config)
        session.add_article(self.article)
        result = session.analyze()
        candidate = next(item for item in result.candidates if item.value == "模型通过")
        self.assertEqual(candidate.distinct_sentences, 2)
        self.assertEqual(candidate.distinct_articles, 1)
        for occurrence in candidate.occurrences:
            self.assertEqual(
                self.article.content[occurrence.article_start:occurrence.article_end],
                candidate.value,
            )
        self.assertGreaterEqual(candidate.distinct_right_contexts, 1)

    def test_single_sentence_does_not_create_repeated_sentence_candidate(self):
        session = ArticleLearningSession(self.config)
        session.add_article(Observation.create(
            "single", "只有一句不同内容。", "source-single"
        ))
        self.assertEqual(session.analyze().candidates, ())

    def test_article_add_is_idempotent_and_id_collision_rejected(self):
        session = ArticleLearningSession(self.config)
        self.assertTrue(session.add_article(self.article))
        before = session.snapshot()
        self.assertFalse(session.add_article(self.article))
        self.assertEqual(before, session.snapshot())
        with self.assertRaisesRegex(ValueError, "different content"):
            session.add_article(Observation.create(
                "article-1", "完全不同的内容。", "source-a"
            ))

    def test_snapshot_restore_reproduces_candidates_exactly(self):
        session = ArticleLearningSession(self.config)
        session.add_article(self.article)
        session.add_article(Observation.create(
            "article-2", "模型通过观察积累经验。", "source-b"
        ))
        payload = session.snapshot()
        restored = ArticleLearningSession.restore(copy.deepcopy(payload))
        self.assertEqual(restored.snapshot(), payload)
        self.assertEqual(restored.analyze(), session.analyze())

    def test_tampered_raw_article_is_rejected(self):
        session = ArticleLearningSession(self.config)
        session.add_article(self.article)
        payload = copy.deepcopy(session.snapshot())
        payload["articles"][0]["content"] = "被篡改的文章。"
        with self.assertRaises(ValueError):
            ArticleLearningSession.restore(payload)

    def test_repeated_candidate_is_not_promoted_to_semantic_knowledge(self):
        session = ArticleLearningSession(self.config)
        session.add_article(self.article)
        candidate = next(
            item for item in session.analyze().candidates
            if item.value == "模型通过"
        )
        self.assertEqual(candidate.status, "CANDIDATE")
        self.assertEqual(candidate.evidence_kind, "REPEATED_SURFACE_PATTERN")


if __name__ == "__main__":
    unittest.main()
