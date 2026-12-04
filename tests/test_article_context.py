import unittest
from dataclasses import replace

from nca.article_context import (
    analyze_article_contexts,
    analyze_candidate_context,
    compare_context_variation,
)
from nca.article_learning import ArticleLearningSession
from nca.candidate_discovery import CandidateDiscoveryConfig
from nca.cognition import Observation


class ArticleContextTests(unittest.TestCase):
    def setUp(self):
        self.config = CandidateDiscoveryConfig(
            min_length=2, max_length=2, min_occurrences=2,
            context_window=2, min_distinct_observations=2,
            min_distinct_sources=1, min_distinct_content_hashes=1,
            min_distinct_content_families=1,
        )
        self.session = ArticleLearningSession(self.config)
        self.session.add_article(Observation.create(
            "fruit-article", "我吃苹果。苹果很甜。", "source-fruit"
        ))
        self.session.add_article(Observation.create(
            "company-article", "苹果公司。苹果手机。", "source-company"
        ))

    def target(self, result=None):
        result = result or self.session.analyze()
        return next(item for item in result.candidates if item.value == "苹果")

    def test_same_surface_form_retains_distinct_exact_contexts(self):
        variation = analyze_candidate_context(self.target())
        self.assertEqual(variation.occurrence_count, 4)
        self.assertGreaterEqual(variation.context_group_count, 3)
        signatures = {
            (group.left_context, group.right_context)
            for group in variation.groups
        }
        self.assertIn(("我吃", "。"), signatures)
        self.assertIn(("", "公司"), signatures)
        self.assertIn(("", "手机"), signatures)

    def test_context_groups_keep_occurrence_provenance(self):
        variation = analyze_candidate_context(self.target())
        for group in variation.groups:
            self.assertEqual(group.occurrence_count, len(group.occurrences))
            for occurrence in group.occurrences:
                self.assertEqual(
                    occurrence.article_id in {"fruit-article", "company-article"},
                    True,
                )
                self.assertEqual(
                    occurrence.article_start < occurrence.article_end, True
                )

    def test_context_variation_is_not_promoted_to_semantics(self):
        variation = analyze_candidate_context(self.target())
        self.assertEqual(variation.status, "CONTEXT_VARIATION_ONLY")
        self.assertEqual(variation.interpretation, "UNDETERMINED")

    def test_new_article_adds_contexts_without_erasing_old_contexts(self):
        before = analyze_candidate_context(self.target())
        self.session.add_article(Observation.create(
            "new-article", "切开苹果。苹果成熟。", "source-new"
        ))
        after = analyze_candidate_context(self.target())
        delta = compare_context_variation(before, after)
        before_ids = {group.context_id for group in before.groups}
        after_ids = {group.context_id for group in after.groups}
        self.assertTrue(before_ids.issubset(after_ids))
        self.assertGreater(len(delta.added_context_ids), 0)
        self.assertEqual(delta.removed_context_ids, ())
        self.assertGreater(delta.after_occurrences, delta.before_occurrences)

    def test_context_delta_rejects_different_candidate_identity(self):
        before = analyze_candidate_context(self.target())
        other = replace(
            analyze_candidate_context(self.target()),
            candidate_id="different",
        )
        with self.assertRaisesRegex(ValueError, "same candidate identity"):
            compare_context_variation(before, other)

    def test_all_candidate_context_analyses_are_deterministic(self):
        result = self.session.analyze()
        first = analyze_article_contexts(result)
        second = analyze_article_contexts(result)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
