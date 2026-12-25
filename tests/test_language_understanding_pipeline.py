import unittest

from nca.language_understanding_pipeline import LanguageUnderstandingAcquisition


class LanguageUnderstandingAcquisitionTests(unittest.TestCase):
    def make_pipeline(self):
        return LanguageUnderstandingAcquisition(
            boundary_min_occurrences=1,
            boundary_min_distinct_observations=1,
            boundary_min_cohesion=-100.0,
            max_candidates=512,
            window_radius=1,
            function_min_occurrences=2,
        )

    def test_single_entry_point_runs_raw_to_frame_induction(self):
        observations = {
            "a": "小明喜欢苹果", "b": "小红喜欢香蕉", "c": "小李喜欢梨子",
            "d": "小明讨厌苹果", "e": "小红讨厌香蕉", "f": "小李讨厌梨子",
        }
        report = self.make_pipeline().fit(observations)
        self.assertTrue(report["stages"]["lexical_and_functional"]["candidate_surface_count"])
        self.assertIn("ordered_construction_frames", report["stages"])
        self.assertIn("frame_contrasts", report["stages"])
        self.assertTrue(report["capability_boundary"]["automatic_candidate_discovery"])
        self.assertFalse(report["capability_boundary"]["pos_tags_assigned"])
        self.assertFalse(report["capability_boundary"]["semantic_roles_assigned"])
        self.assertEqual(report["stages"]["event_grounding"]["archived_observation_count"], 6)

    def test_unseen_surface_transfer_is_structural_only(self):
        pipeline = self.make_pipeline()
        pipeline.fit({
            "a": "小明喜欢苹果", "b": "小红喜欢香蕉", "c": "小李喜欢梨子",
        })
        result = pipeline.analyze_unseen("new", "小王喜欢西瓜", ("小王", "西瓜"))
        self.assertGreater(result["candidate_trace_count"], 0)
        self.assertIn("matching_frames", result)
        self.assertTrue(all(
            item["role_interpretation"] == "NOT_ASSIGNED"
            for item in result["matching_frames"]
        ))
        self.assertEqual(len(pipeline.event_archive.observations), 4)

    def test_independent_event_grounding_integrates_with_pipeline(self):
        pipeline = self.make_pipeline()
        pipeline.fit({"a": "小明把杯子打碎了", "b": "杯子被小明弄碎了"})
        pipeline.ground_observation(
            "g1", "a", "event-1", "USER_CONFIRMED", "confirmation-1",
        )
        pipeline.ground_observation(
            "g2", "b", "event-1", "EXTERNAL_OBSERVATION", "camera-record-1",
        )
        result = pipeline.compare_grounded_expressions("a", "b")
        self.assertEqual(result["relation"], "SAME_GROUNDED_EVENT")
        self.assertEqual(result["status"], "SUPPORTED")

    def test_structural_inference_cannot_ground_its_own_event(self):
        pipeline = self.make_pipeline()
        pipeline.fit({"a": "甲喜欢乙"})
        with self.assertRaises(ValueError):
            pipeline.ground_observation(
                "g1", "a", "event-1", "MODEL_INFERENCE", "model-output",
            )

    def test_requires_fit(self):
        with self.assertRaises(ValueError):
            self.make_pipeline().analyze_unseen("x", "原始句子")


if __name__ == "__main__":
    unittest.main()
