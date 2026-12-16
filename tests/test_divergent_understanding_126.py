import unittest

from experiments.divergent_understanding_126 import (
    Candidate, DivergentUnderstanding, FeedbackRelation, apple_fixture,
)


class DivergentUnderstanding126Tests(unittest.TestCase):
    def setUp(self):
        self.model = apple_fixture()

    def test_input_activates_multiple_pre_supplied_knowledge_directions(self):
        result = self.model.run("苹果", feedback=False)
        active = {item["candidate_id"] for item in result["active_candidates"]}
        self.assertTrue({"apple", "apple_visual", "apple_flavor", "apple_episode"} <= active)
        self.assertEqual(result["feedback_log"], [])

    def test_green_attribute_binds_to_apple_and_preserves_conflict(self):
        result = self.model.run("绿色的苹果")
        self.assertTrue(any(
            item["object_candidate_id"] == "apple" and
            item["attribute_candidate_id"] == "green"
            for item in result["bindings"]
        ))
        self.assertTrue(any(
            set(item["candidate_ids"]) == {"green", "red_generalization"} and
            item["resolution"] == "UNRESOLVED"
            for item in result["conflicts"]
        ))

    def test_event_roles_match_speaker_and_object(self):
        result = self.model.run("我吃了一个苹果")
        matched = {
            (item["source_id"], item["target_id"], item["relation_type"])
            for item in result["feedback_log"]
        }
        self.assertIn(("eat_event", "apple", "ROLE_MATCH"), matched)
        self.assertIn(("eat_event", "speaker", "ROLE_MATCH"), matched)

    def test_feedback_path_is_auditable(self):
        result = self.model.run("苹果")
        self.assertTrue(any(item["via"] == "INPUT" for item in result["activation_log"]))
        self.assertTrue(any(item["relation_type"] == "SUPPLEMENTS"
                            for item in result["feedback_log"]))
        self.assertTrue(all(item["rationale"] for item in result["feedback_log"]))

    def test_external_flavor_is_not_claimed_as_machine_experience(self):
        result = self.model.run("苹果")
        flavor = next(item for item in result["active_candidates"]
                      if item["candidate_id"] == "apple_flavor")
        self.assertEqual(flavor["provenance_type"], "external_description")
        self.assertEqual(flavor["provenance_ref"], "fixture:external-flavor-01")

    def test_feedback_is_bounded_by_iteration_budget(self):
        result = self.model.run("绿色的苹果", max_iterations=1)
        self.assertLessEqual(result["iterations"], 1)
        self.assertEqual(result["iteration_budget"], 1)

    def test_deterministic_ordering(self):
        first = self.model.run("苹果")
        second = self.model.run("苹果")
        self.assertEqual(first, second)
        self.assertEqual(
            [item["candidate_id"] for item in first["active_candidates"]],
            sorted(item["candidate_id"] for item in first["active_candidates"]),
        )

    def test_empty_input_rejected(self):
        with self.assertRaises(ValueError):
            self.model.run("   ")

    def test_duplicate_candidate_ids_rejected(self):
        candidate = Candidate("same", "OBJECT", "x", ("x",),
                              "learned_from_text", "fixture:x")
        with self.assertRaises(ValueError):
            DivergentUnderstanding((candidate, candidate), ())

    def test_unknown_relation_type_rejected(self):
        with self.assertRaises(ValueError):
            FeedbackRelation("a", "b", "VOTES", "not a supported feedback relation")

    def test_unknown_relation_endpoint_rejected(self):
        candidate = Candidate("a", "OBJECT", "x", ("x",),
                              "learned_from_text", "fixture:x")
        with self.assertRaises(ValueError):
            DivergentUnderstanding((candidate,), (
                FeedbackRelation("a", "missing", "SUPPLEMENTS", "invalid edge"),
            ))

    def test_negative_iteration_budget_rejected(self):
        with self.assertRaises(ValueError):
            self.model.run("苹果", max_iterations=-1)

    def test_unknown_token_is_preserved_not_invented(self):
        result = self.model.run("紫色的苹果")
        self.assertIn("紫色的", result["unknown_segments"])
        self.assertFalse(any(item["candidate_id"] == "purple"
                             for item in result["active_candidates"]))

    def test_no_feedback_condition_does_not_apply_relations(self):
        result = self.model.run("绿色的苹果", feedback=False)
        self.assertEqual(result["feedback_log"], [])
        self.assertEqual(result["bindings"], [])
        self.assertEqual(result["conflicts"], [])


if __name__ == "__main__":
    unittest.main()
