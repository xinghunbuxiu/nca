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

    def test_grounded_construction_learning_links_forms_to_event_concepts(self):
        pipeline = self.make_pipeline()
        pipeline.fit({
            "a": "小明喜欢苹果", "b": "小红喜欢香蕉", "c": "小李喜欢梨子",
        })
        for event_id, observation_id in (("e1", "a"), ("e2", "b"), ("e3", "c")):
            pipeline.record_event_instance(event_id, "sensor-" + event_id)
            pipeline.adjudicate_event_concept(
                "adj-" + event_id, event_id, "preference-event",
                "USER_CONFIRMED", "review-" + event_id,
            )
            pipeline.ground_observation(
                "ground-" + event_id, observation_id, event_id,
                "EXTERNAL_OBSERVATION", "independent-" + event_id,
            )
        report = pipeline.learn_grounded_constructions()
        self.assertEqual(report["status"], "GROUNDED_CONSTRUCTION_ASSOCIATIONS")
        self.assertEqual(report["grounded_observation_count"], 3)
        self.assertEqual(report["concept_count"], 1)
        self.assertTrue(report["concepts"][0]["constructions"])
        self.assertTrue(all(
            row["semantic_roles"] == "NOT_ASSIGNED"
            for row in report["concepts"][0]["constructions"]
        ))

    def test_conflicting_grounding_is_excluded_from_construction_learning(self):
        pipeline = self.make_pipeline()
        pipeline.fit({"a": "甲喜欢乙", "b": "丙喜欢丁", "c": "戊喜欢己"})
        for event_id in ("e1", "e2", "e3", "other"):
            pipeline.record_event_instance(event_id, "source-" + event_id)
            pipeline.adjudicate_event_concept(
                "adj-" + event_id, event_id, "concept",
                "USER_CONFIRMED", "review-" + event_id,
            )
        pipeline.ground_observation("g1", "a", "e1", "USER_CONFIRMED", "s1")
        pipeline.ground_observation("g2", "a", "other", "USER_CONFIRMED", "s2")
        pipeline.ground_observation("g3", "b", "e2", "USER_CONFIRMED", "s3")
        report = pipeline.learn_grounded_constructions()
        self.assertIn("a", report["rejected_observation_ids"]["CONFLICTING_EVENT_GROUNDING"])
        self.assertNotIn("a", {
            oid for concept in report["concepts"]
            for construction in concept["constructions"]
            for oid in construction["supporting_observation_ids"]
        })

    def test_structural_inference_cannot_ground_its_own_event(self):
        pipeline = self.make_pipeline()
        pipeline.fit({"a": "甲喜欢乙"})
        with self.assertRaises(ValueError):
            pipeline.ground_observation(
                "g1", "a", "event-1", "MODEL_INFERENCE", "model-output",
            )


    def test_lexical_grounding_reports_feature_associations_without_claiming_meaning(self):
        pipeline = self.make_pipeline()
        pipeline.fit({
            "a": "小明喜欢苹果", "b": "小红喜欢香蕉", "c": "小李喜欢梨子",
        })
        for event_id, observation_id in (("e1", "a"), ("e2", "b"), ("e3", "c")):
            pipeline.record_event_instance(event_id, "sensor-" + event_id)
            pipeline.adjudicate_event_concept(
                "adj-" + event_id, event_id, "preference-event",
                "USER_CONFIRMED", "review-" + event_id,
            )
            pipeline.ground_observation(
                "ground-" + event_id, observation_id, event_id,
                "EXTERNAL_OBSERVATION", "independent-" + event_id,
            )
            pipeline.record_event_feature(
                "feature-" + event_id, event_id, "outcome", "preference",
                "TASK_OUTCOME", "task-" + event_id,
            )
        report = pipeline.learn_lexical_grounding()
        self.assertEqual(report["status"], "EVIDENCE_BOUNDED_LEXICAL_GROUNDING_HYPOTHESES")
        self.assertGreater(report["hypothesis_count"], 0)
        self.assertTrue(all(
            item["interpretation"] == "GROUNDED_ASSOCIATION_HYPOTHESIS"
            for item in report["hypotheses"]
        ))
        self.assertTrue(any(
            item["status"] == "STABLE_FEATURE_ASSOCIATION_CANDIDATE"
            for item in report["hypotheses"]
        ))

    def test_lexical_grounding_exposes_missing_feature_coverage(self):
        pipeline = self.make_pipeline()
        pipeline.fit({
            "a": "小明喜欢苹果", "b": "小红喜欢香蕉", "c": "小李喜欢梨子",
        })
        for event_id, observation_id in (("e1", "a"), ("e2", "b"), ("e3", "c")):
            pipeline.record_event_instance(event_id, "sensor-" + event_id)
            pipeline.adjudicate_event_concept(
                "adj-" + event_id, event_id, "preference-event",
                "USER_CONFIRMED", "review-" + event_id,
            )
            pipeline.ground_observation(
                "ground-" + event_id, observation_id, event_id,
                "EXTERNAL_OBSERVATION", "independent-" + event_id,
            )
        for event_id in ("e1", "e2"):
            pipeline.record_event_feature(
                "feature-" + event_id, event_id, "outcome", "preference",
                "TASK_OUTCOME", "task-" + event_id,
            )
        report = pipeline.learn_lexical_grounding()
        self.assertTrue(report["hypotheses"])
        self.assertTrue(any(
            item["eligible_concept_event_count"] == 3
            and item["feature_observed_event_count"] == 2
            and item["feature_coverage_status"] == "INCOMPLETE_CONCEPT_FEATURE_COVERAGE"
            and "e3" in item["missing_feature_event_ids"]
            for item in report["hypotheses"]
        ))

    def test_lexical_grounding_compares_same_surface_across_contexts(self):
        pipeline = self.make_pipeline()
        observations = {
            "a": "甲X乙", "b": "丙X丁", "c": "戊X己", "d": "庚X辛",
        }
        pipeline.fit(observations)
        traces = []
        for observation_id, left_gap in (
            ("a", "context-A"), ("b", "context-A"),
            ("c", "context-B"), ("d", "context-B"),
        ):
            traces.append({
                "observation_id": observation_id,
                "left": {"surface": "L"},
                "center": {"surface": "X"},
                "right": {"surface": "R"},
                "left_gap": left_gap,
                "right_gap": "",
            })
        for index, (event_id, observation_id, outcome) in enumerate((
            ("e1", "a", "positive"), ("e2", "b", "positive"),
            ("e3", "c", "negative"), ("e4", "d", "negative"),
        )):
            pipeline.record_event_instance(event_id, "sensor-" + event_id)
            pipeline.adjudicate_event_concept(
                "adj-" + event_id, event_id, "same-event-concept",
                "USER_CONFIRMED", "review-" + event_id,
            )
            pipeline.ground_observation(
                "ground-" + event_id, observation_id, event_id,
                "EXTERNAL_OBSERVATION", "source-" + event_id,
            )
            pipeline.record_event_feature(
                "feature-" + event_id, event_id, "outcome", outcome,
                "TASK_OUTCOME", "task-" + event_id,
            )
        report = pipeline.lexical_grounding.fit({"trace_records": traces})
        comparison = next(
            item for item in report["cross_context_comparisons"]
            if item["candidate_surface"] == "X" and item["feature_key"] == "outcome"
        )
        self.assertEqual(comparison["context_count"], 2)
        self.assertEqual(comparison["status"], "CROSS_CONTEXT_DISTRIBUTION_DIFFERS")
        self.assertEqual(
            [profile["feature_value_proportions"] for profile in comparison["contexts"]],
            [{"positive": 1.0}, {"negative": 1.0}],
        )
        self.assertEqual(
            comparison["interpretation"], "CONTEXT_CONDITIONED_ASSOCIATION_DIAGNOSTIC",
        )

    def test_lexical_grounding_rejects_self_generated_event_features(self):
        pipeline = self.make_pipeline()
        pipeline.fit({"a": "甲喜欢乙", "b": "丙喜欢丁", "c": "戊喜欢己"})
        pipeline.record_event_instance("e1", "sensor")
        with self.assertRaises(ValueError):
            pipeline.record_event_feature(
                "f1", "e1", "meaning", "likes",
                "MODEL_INFERENCE", "model-output",
            )

    def test_requires_fit(self):
        with self.assertRaises(ValueError):
            self.make_pipeline().analyze_unseen("x", "原始句子")


if __name__ == "__main__":
    unittest.main()
