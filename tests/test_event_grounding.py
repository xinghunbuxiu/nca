import unittest

from nca.event_grounding import (
    EventGrounding, EventGroundingArchive, LanguageObservation,
)


class EventGroundingArchiveTests(unittest.TestCase):
    def setUp(self):
        self.archive = EventGroundingArchive()
        self.archive.add_observation(LanguageObservation("o1", "小明把杯子打碎了", "chat-1"))
        self.archive.add_observation(LanguageObservation("o2", "杯子被小明弄碎了", "chat-2"))
        self.archive.add_observation(LanguageObservation("o3", "小明拿起杯子", "chat-3"))

    def ground(self, gid, oid, event):
        self.archive.add_grounding(EventGrounding(
            gid, oid, event, "USER_CONFIRMED", "confirmation-1",
        ))

    def test_two_different_expressions_can_share_one_grounded_event(self):
        self.ground("g1", "o1", "event-42")
        self.ground("g2", "o2", "event-42")
        result = self.archive.compare("o1", "o2")
        self.assertEqual(result["status"], "SUPPORTED")
        self.assertEqual(result["relation"], "SAME_GROUNDED_EVENT")
        self.assertTrue(result["semantic_equivalence_claim"])
        self.assertFalse(result["semantic_contradiction_claim"])

    def test_distinct_events_do_not_mean_opposite_semantics(self):
        self.ground("g1", "o1", "event-42")
        self.ground("g2", "o3", "event-43")
        result = self.archive.compare("o1", "o3")
        self.assertEqual(result["status"], "DIFFERENT_EVENT_IDENTITIES_ONLY")
        self.assertEqual(result["relation"], "NOT_ESTABLISHED")
        self.assertFalse(result["semantic_contradiction_claim"])

    def test_ungrounded_observations_are_retained_and_comparison_abstains(self):
        result = self.archive.compare("o1", "o2")
        self.assertEqual(result["status"], "INSUFFICIENT_GROUNDING")
        self.assertEqual(len(self.archive.observations), 3)

    def test_conflicting_groundings_force_abstention_and_are_not_deleted(self):
        self.ground("g1", "o1", "event-42")
        self.ground("g2", "o1", "event-99")
        self.ground("g3", "o2", "event-42")
        result = self.archive.compare("o1", "o2")
        self.assertEqual(result["status"], "CONFLICTING_GROUNDING")
        self.assertEqual(len(self.archive.groundings), 3)

    def test_model_inference_cannot_be_used_as_independent_grounding(self):
        with self.assertRaises(ValueError):
            self.archive.add_grounding(EventGrounding(
                "g1", "o1", "event-42", "MODEL_INFERENCE", "model-output",
            ))

    def test_grounding_must_reference_an_archived_observation(self):
        with self.assertRaises(ValueError):
            self.archive.add_grounding(EventGrounding(
                "g1", "missing", "event-42", "USER_CONFIRMED", "confirmation-1",
            ))

    def test_expression_groups_preserve_evidence_and_raw_text(self):
        self.ground("g1", "o1", "event-42")
        self.ground("g2", "o2", "event-42")
        group = self.archive.expression_groups()["groups"][0]
        self.assertEqual(group["distinct_expression_count"], 2)
        self.assertEqual(
            {x["raw_text"] for x in group["expressions"]},
            {"小明把杯子打碎了", "杯子被小明弄碎了"},
        )


if __name__ == "__main__":
    unittest.main()
