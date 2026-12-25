import unittest

from nca.language_understanding_pipeline import LanguageUnderstandingAcquisition


class LanguageUnderstandingAcquisitionTests(unittest.TestCase):
    def test_single_entry_point_runs_raw_to_frame_induction(self):
        observations = {
            "a": "小明喜欢苹果",
            "b": "小红喜欢香蕉",
            "c": "小李喜欢梨子",
            "d": "小明讨厌苹果",
            "e": "小红讨厌香蕉",
            "f": "小李讨厌梨子",
        }
        pipeline = LanguageUnderstandingAcquisition(
            boundary_min_occurrences=1,
            boundary_min_distinct_observations=1,
            boundary_min_cohesion=-100.0,
            max_candidates=512,
            window_radius=1,
            function_min_occurrences=2,
        )
        report = pipeline.fit(observations)
        self.assertTrue(report["stages"]["lexical_and_functional"]["candidate_surface_count"])
        self.assertIn("ordered_construction_frames", report["stages"])
        self.assertTrue(report["capability_boundary"]["automatic_candidate_discovery"])
        self.assertFalse(report["capability_boundary"]["pos_tags_assigned"])
        self.assertFalse(report["capability_boundary"]["semantic_roles_assigned"])

    def test_unseen_surface_transfer_is_structural_only(self):
        observations = {
            "a": "小明喜欢苹果",
            "b": "小红喜欢香蕉",
            "c": "小李喜欢梨子",
        }
        pipeline = LanguageUnderstandingAcquisition(
            boundary_min_occurrences=1,
            boundary_min_distinct_observations=1,
            boundary_min_cohesion=-100.0,
            max_candidates=512,
        )
        pipeline.fit(observations)
        result = pipeline.analyze_unseen(
            "new", "小王喜欢西瓜", ("小王", "西瓜")
        )
        self.assertGreater(result["candidate_trace_count"], 0)
        self.assertIn("matching_frames", result)
        self.assertTrue(all(
            item["role_interpretation"] == "NOT_ASSIGNED"
            for item in result["matching_frames"]
        ))

    def test_requires_fit(self):
        with self.assertRaises(ValueError):
            LanguageUnderstandingAcquisition().analyze_unseen("x", "原始句子")


if __name__ == "__main__":
    unittest.main()
