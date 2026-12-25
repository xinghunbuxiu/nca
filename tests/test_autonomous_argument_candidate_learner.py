import unittest
from nca.autonomous_argument_candidate_learner import AutonomousArgumentCandidateLearner


class AutonomousArgumentCandidateLearnerTests(unittest.TestCase):
    def setUp(self):
        self.train = {
            "s1": "小明吃苹果", "s2": "小红吃香蕉",
            "s3": "小明把苹果吃了", "s4": "小红把香蕉吃了",
            "s5": "苹果被小明吃了", "s6": "香蕉被小红吃了",
        }
        self.learner = AutonomousArgumentCandidateLearner(max_argument_length=3, window_radius=6)
        self.report = self.learner.fit(self.train, predicates=("吃",))

    def test_discovers_candidates_without_entity_inventory(self):
        self.assertGreater(self.report["candidate_surface_count"], 0)
        self.assertFalse(self.report["entity_inventory_used"])
        self.assertFalse(self.report["semantic_role_labels_used"])

    def test_unseen_entity_spans_are_proposed_from_raw_text(self):
        result = self.learner.propose("held", "阿青把梨吃了", top_k=100)
        spans = {(x["start"], x["end"], x["surface"]) for x in result["all_candidate_spans"]}
        self.assertIn((0, 2, "阿青"), spans)
        self.assertIn((3, 4, "梨"), spans)
        self.assertEqual(result["interpretation"], "UNLABELED_SPAN_PROPOSALS_NOT_CONFIRMED_ARGUMENTS")

    def test_preserves_offsets_and_predicate_link(self):
        result = self.learner.propose("held", "梨被阿青吃了", top_k=100)
        target = [x for x in result["all_candidate_spans"] if x["surface"] == "阿青"]
        self.assertTrue(target)
        self.assertTrue(all(x["predicate"] == "吃" for x in target))

    def test_requires_fit(self):
        with self.assertRaisesRegex(ValueError, "fit"):
            AutonomousArgumentCandidateLearner().propose("x", "狗咬人")


if __name__ == "__main__":
    unittest.main()
