import unittest

from nca.induced_construction_frames import UnsupervisedFrameInducer


class UnsupervisedFrameInducerTests(unittest.TestCase):
    def test_induces_ordered_frame_from_repeated_substitution(self):
        observations = {
            "a": "狗咬人",
            "b": "猫咬鱼",
            "c": "人咬狗",
        }
        learner = UnsupervisedFrameInducer(min_distinct_outer_pairs=2)
        report = learner.fit(observations, ["狗", "猫", "人", "鱼", "咬"])
        frames = [x for x in report["frames"] if x["center_candidate"] == "咬"]
        self.assertTrue(frames)
        self.assertTrue(any(
            {tuple(pair) for pair in frame["ordered_outer_pairs"]} >= {
                ("狗", "人"), ("猫", "鱼"), ("人", "狗")
            }
            for frame in frames
        ))
        self.assertFalse(report["semantic_role_labels_used"])
        self.assertEqual(frames[0]["semantic_roles"], "NOT_ASSIGNED")

    def test_reverse_order_is_not_collapsed(self):
        observations = {"a": "狗咬人", "b": "人咬狗"}
        learner = UnsupervisedFrameInducer(min_distinct_outer_pairs=2)
        learner.fit(observations, ["狗", "人", "咬"])
        traces = learner._traces
        pairs = {
            (x.left.surface, x.center.surface, x.right.surface)
            for x in traces if x.center.surface == "咬"
        }
        self.assertIn(("狗", "咬", "人"), pairs)
        self.assertIn(("人", "咬", "狗"), pairs)

    def test_unseen_entity_can_match_frame_without_role_assignment(self):
        learner = UnsupervisedFrameInducer(min_distinct_outer_pairs=2)
        learner.fit(
            {"a": "狗咬人", "b": "猫咬鱼"},
            ["狗", "猫", "人", "鱼", "咬"],
        )
        result = learner.analyze("heldout", "狼咬鹿", ["狼", "咬", "鹿"])
        self.assertGreater(result["candidate_trace_count"], 0)
        self.assertTrue(result["matching_frames"])
        self.assertTrue(all(
            row["role_interpretation"] == "NOT_ASSIGNED"
            for row in result["matching_frames"]
        ))

    def test_exact_gap_keeps_negation_and_modifier_contrasts_separate(self):
        learner = UnsupervisedFrameInducer(min_distinct_outer_pairs=2)
        learner.fit(
            {
                "a": "狗咬人", "b": "猫咬鱼",
                "c": "狗不咬人", "d": "猫不咬鱼",
                "e": "狗狠狠咬人", "f": "猫狠狠咬鱼",
            },
            ["狗", "猫", "人", "鱼", "咬", "不", "狠狠"],
        )
        frames = learner.frames()
        gaps = {(x["left_gap"], x["right_gap"]) for x in frames if x["center_candidate"] == "咬"}
        self.assertIn(("", ""), gaps)
        self.assertIn(("不", ""), gaps)
        self.assertIn(("狠狠", ""), gaps)

    def test_rejects_invalid_inputs(self):
        learner = UnsupervisedFrameInducer()
        with self.assertRaises(ValueError):
            learner.fit({}, ["词"])
        with self.assertRaises(ValueError):
            learner.fit({"a": "狗咬人"}, [])


if __name__ == "__main__":
    unittest.main()
