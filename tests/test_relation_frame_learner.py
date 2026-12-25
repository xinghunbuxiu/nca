import unittest
from nca.relation_frame_learner import RelationFrameLearner


class RelationFrameLearnerTests(unittest.TestCase):
    def test_reversing_arguments_preserves_direction_in_trace(self):
        learner = RelationFrameLearner()
        learner.fit(
            {"a": "狗咬人", "b": "人咬狗"},
            predicates=("咬",), arguments=("狗", "人"),
        )
        traces = learner.training_traces()
        self.assertEqual(len(traces), 2)
        pairs = {
            (x["left_argument"]["surface"], x["right_argument"]["surface"])
            for x in traces
        }
        self.assertEqual(pairs, {("狗", "人"), ("人", "狗")})
        self.assertNotEqual(traces[0]["left_argument"], traces[1]["left_argument"])

    def test_unseen_entity_substitution_keeps_learned_surface_order(self):
        learner = RelationFrameLearner()
        report = learner.fit(
            {"a": "小明吃苹果", "b": "小红吃香蕉"},
            predicates=("吃",), arguments=("小明", "小红", "苹果", "香蕉"),
        )
        self.assertEqual(report["relation_occurrence_count"], 2)
        heldout = learner.analyze("heldout", "阿青吃梨", additional_arguments=("阿青", "梨"))
        self.assertEqual(heldout["diagnostics"]["trace_count"], 1)
        trace = heldout["traces"][0]
        self.assertEqual(trace["left_argument"]["surface"], "阿青")
        self.assertEqual(trace["right_argument"]["surface"], "梨")
        self.assertEqual(heldout["diagnostics"]["role_interpretation"], "NOT_ASSIGNED")

    def test_raw_offsets_are_unicode_codepoint_half_open(self):
        learner = RelationFrameLearner()
        learner.fit({"x": "小明吃苹果"}, predicates=("吃",), arguments=("小明", "苹果"))
        trace = learner.training_traces()[0]
        self.assertEqual(trace["predicate_start"], 2)
        self.assertEqual(trace["predicate_end"], 3)
        self.assertEqual((trace["left_argument"]["start"], trace["left_argument"]["end"]), (0, 2))
        self.assertEqual((trace["right_argument"]["start"], trace["right_argument"]["end"]), (3, 5))

    def test_unknown_predicate_is_not_fabricated(self):
        learner = RelationFrameLearner()
        learner.fit({"x": "小明吃苹果"}, predicates=("吃",), arguments=("小明", "苹果"))
        result = learner.analyze("y", "小明喜欢梨", additional_arguments=("小明", "梨"))
        self.assertEqual(result["traces"], [])

    def test_requires_fit_and_validates_inputs(self):
        with self.assertRaisesRegex(ValueError, "fit"):
            RelationFrameLearner().analyze("x", "狗咬人")
        with self.assertRaises(ValueError):
            RelationFrameLearner().fit({"x": "狗咬人"}, predicates=("咬",), arguments=())
        with self.assertRaises(ValueError):
            RelationFrameLearner().fit({"x": "狗咬人"}, predicates=("咬", "咬"), arguments=("狗", "人"))


if __name__ == "__main__":
    unittest.main()
