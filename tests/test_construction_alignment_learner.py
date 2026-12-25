import unittest
from nca.construction_alignment_learner import ConstructionAlignmentLearner


class ConstructionAlignmentLearnerTests(unittest.TestCase):
    def setUp(self):
        self.train = {
            "svo1": "小明吃苹果", "ba1": "小明把苹果吃了", "bei1": "苹果被小明吃了",
            "svo2": "小红吃香蕉", "ba2": "小红把香蕉吃了", "bei2": "香蕉被小红吃了",
        }
        self.args = ("小明", "苹果", "小红", "香蕉")
        self.learner = ConstructionAlignmentLearner(min_alignment_pairs=2)
        self.report = self.learner.fit(self.train, predicates=("吃",), arguments=self.args)

    def test_learns_two_noncanonical_construction_alignments(self):
        self.assertEqual(self.report["canonical_pair_count"], 2)
        # The SVO baseline is also learned as a third, identity construction.
        self.assertEqual(self.report["learned_construction_count"], 3)
        orientations = {x["signature"]: x["orientation"] for x in self.report["learned_constructions"]}
        self.assertEqual(orientations["LL|把"], "same")
        self.assertEqual(orientations["LL|被"], "reversed")
        self.assertEqual(orientations["LR|吃"], "same")
        self.assertFalse(self.report["role_labels_used"])

    def test_heldout_ba_and_bei_transfer_to_new_entities(self):
        ba = self.learner.analyze("held-ba", "阿青把梨吃了", additional_arguments=("阿青", "梨"))
        bei = self.learner.analyze("held-bei", "梨被阿青吃了", additional_arguments=("阿青", "梨"))
        self.assertEqual(ba["frames"][0]["canonical_argument_order"], ["阿青", "梨"])
        self.assertEqual(bei["frames"][0]["canonical_argument_order"], ["阿青", "梨"])
        self.assertEqual(ba["diagnostics"]["semantic_roles"], "NOT_ASSIGNED")
        self.assertEqual(bei["diagnostics"]["semantic_roles"], "NOT_ASSIGNED")

    def test_unseen_construction_abstains(self):
        result = self.learner.analyze("held-unknown", "梨让阿青吃了", additional_arguments=("阿青", "梨"))
        self.assertEqual(result["diagnostics"]["aligned_frame_count"], 0)
        self.assertEqual(result["frames"][0]["alignment_status"], "UNKNOWN_CONSTRUCTION")

    def test_reverse_svo_is_not_collapsed(self):
        result = self.learner.analyze("reverse", "苹果吃小明", additional_arguments=("小明", "苹果"))
        self.assertEqual(result["frames"][0]["canonical_argument_order"], ["苹果", "小明"])

    def test_ambiguous_argument_inventory_abstains(self):
        learner = ConstructionAlignmentLearner()
        report = learner.fit({"x": "小明和小红吃苹果"}, predicates=("吃",), arguments=("小明", "小红", "苹果"))
        self.assertEqual(report["extracted_frame_count"], 0)

    def test_requires_fit(self):
        with self.assertRaisesRegex(ValueError, "fit"):
            ConstructionAlignmentLearner().analyze("x", "狗咬人")


if __name__ == "__main__":
    unittest.main()
