import unittest

from nca.language_acquisition import (
    DistributionalFunctionLearner,
    LanguageExperienceArchive,
    RawToFunctionalAcquisition,
)


class LanguageExperienceArchiveTests(unittest.TestCase):
    def test_archive_preserves_raw_text_without_parse(self):
        archive = LanguageExperienceArchive()
        first = archive.append("o1", "这句暂时无法理解", source="user", context_id="c1")
        archive.append("o2", "小明喜欢苹果")
        self.assertEqual(first.raw_text, "这句暂时无法理解")
        self.assertEqual(archive.raw_mapping(), {
            "o1": "这句暂时无法理解", "o2": "小明喜欢苹果"
        })
        self.assertEqual(len(archive), 2)

    def test_archive_rejects_duplicate_ids_without_overwriting(self):
        archive = LanguageExperienceArchive()
        archive.append("o1", "原始输入")
        with self.assertRaises(ValueError):
            archive.append("o1", "覆盖输入")
        self.assertEqual(archive.raw_mapping()["o1"], "原始输入")


class DistributionalFunctionLearnerTests(unittest.TestCase):
    def test_induces_usage_profiles_without_pos_or_grammar_labels(self):
        observations = {
            "a": "小明喜欢苹果",
            "b": "小红喜欢香蕉",
            "c": "小明讨厌苹果",
            "d": "小红讨厌香蕉",
        }
        learner = DistributionalFunctionLearner(
            window_radius=1, similarity_threshold=0.3, min_occurrences=2
        )
        result = learner.fit(observations, ["喜欢", "讨厌", "苹果", "香蕉"])
        self.assertEqual(result["pos_labels_used"], False)
        self.assertEqual(result["grammar_rules_used"], False)
        self.assertEqual(learner.profile("喜欢")["status"], "DISTRIBUTIONAL_FUNCTION_HYPOTHESIS")
        self.assertGreater(
            learner.similarity("喜欢", "讨厌")["similarity"],
            learner.similarity("喜欢", "苹果")["similarity"],
        )

    def test_unseen_surface_remains_unknown(self):
        learner = DistributionalFunctionLearner(min_occurrences=2)
        learner.fit({"a": "小明喜欢苹果", "b": "小红喜欢香蕉"}, ["喜欢", "梨"])
        self.assertEqual(learner.profile("梨")["status"], "UNKNOWN")

    def test_complete_link_clustering_is_deterministic(self):
        observations = {
            "a": "甲喜欢苹果",
            "b": "乙喜欢香蕉",
            "c": "丙讨厌苹果",
            "d": "丁讨厌香蕉",
        }
        first = DistributionalFunctionLearner(window_radius=1, similarity_threshold=0.2)
        second = DistributionalFunctionLearner(window_radius=1, similarity_threshold=0.2)
        first.fit(observations, ["喜欢", "讨厌", "苹果", "香蕉"])
        second.fit(dict(reversed(list(observations.items()))), ["香蕉", "苹果", "讨厌", "喜欢"])
        self.assertEqual(first.clusters(), second.clusters())

    def test_rejects_invalid_inputs(self):
        learner = DistributionalFunctionLearner()
        with self.assertRaises(ValueError):
            learner.fit({}, ["词"])
        with self.assertRaises(ValueError):
            learner.fit({"a": "文本"}, [])
        with self.assertRaises(ValueError):
            learner.fit({"a": "文本"}, [""])


class RawToFunctionalAcquisitionTests(unittest.TestCase):
    def test_discovers_candidate_surfaces_from_raw_text_without_manual_lexicon(self):
        observations = {
            "a1": "小明喜欢苹果",
            "a2": "小红喜欢香蕉",
            "a3": "小李喜欢梨子",
            "b1": "小明讨厌苹果",
            "b2": "小红讨厌香蕉",
            "b3": "小李讨厌梨子",
        }
        pipeline = RawToFunctionalAcquisition(
            boundary_min_occurrences=3,
            boundary_min_distinct_observations=2,
            boundary_min_cohesion=-100.0,
            max_candidates=512,
            window_radius=1,
            function_min_occurrences=2,
        )
        result = pipeline.fit(observations)
        surfaces = pipeline.candidate_surfaces()
        self.assertGreater(result["candidate_surface_count"], 0)
        self.assertIn("喜欢", surfaces)
        self.assertIn("讨厌", surfaces)
        self.assertTrue(result["candidate_generation"]["overlapping_candidates_retained"])
        self.assertFalse(result["function_learning"]["pos_labels_used"])
        self.assertEqual(
            pipeline.profile("喜欢")["status"],
            "DISTRIBUTIONAL_FUNCTION_HYPOTHESIS",
        )

    def test_unknown_word_is_not_invented_by_function_stage(self):
        pipeline = RawToFunctionalAcquisition(
            boundary_min_occurrences=2,
            boundary_min_distinct_observations=2,
            boundary_min_cohesion=-100.0,
            max_candidates=512,
        )
        pipeline.fit({"a": "小明喜欢苹果", "b": "小红喜欢香蕉"})
        self.assertEqual(pipeline.profile("火星词")["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
