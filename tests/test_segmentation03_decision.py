import unittest

from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore


class Segmentation03OccurrenceDecisionTests(unittest.TestCase):
    def setUp(self):
        self.observations = {
            "one": "前文山海风铃后文",
            "two": "另一个山海风场景",
        }
        self.store = CandidateHypothesisStore(self.observations)
        self.store.add_occurrence("long", "one", 2, 5, ["e-long"])
        self.store.add_occurrence("short", "one", 2, 4, ["e-short"])
        self.store.add_occurrence("tail", "one", 4, 6, ["e-tail"])
        self.store.add_occurrence("long", "two", 3, 6, ["e-other"])
        self.engine = OccurrenceDecisionEngine(self.store)

    def feedback(self, event_id, sequence, oid, start, end, judgment):
        return OccurrenceFeedback(
            event_id, sequence, oid, start, end, judgment,
            "reviewer", "controlled decision test",
        )

    def test_unreviewed_overlapping_candidates_return_unknown_and_keep_all(self):
        result = self.engine.decide_region("one", 2, 5)
        self.assertEqual(result["decision"], "UNKNOWN")
        self.assertEqual(result["candidate_count"], 3)
        self.assertEqual(result["unresolved_count"], 3)
        self.assertEqual(
            {x["candidate_id"] for x in result["candidates"]},
            {"long", "short", "tail"},
        )

    def test_one_supported_candidate_with_unreviewed_overlap_is_not_unique_winner(self):
        self.store.append_feedback(
            self.feedback("f1", 1, "one", 2, 5, "UNIT_HERE")
        )
        result = self.engine.decide_region("one", 2, 5)
        self.assertEqual(
            result["decision"], "SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES"
        )
        self.assertEqual(result["supported_count"], 1)
        self.assertEqual(result["unresolved_count"], 2)

    def test_one_supported_and_all_alternatives_rejected_is_local_support(self):
        self.store.append_feedback(
            self.feedback("f1", 1, "one", 2, 5, "UNIT_HERE")
        )
        self.store.append_feedback(
            self.feedback("f2", 2, "one", 2, 4, "NOT_UNIT_HERE")
        )
        self.store.append_feedback(
            self.feedback("f3", 3, "one", 4, 6, "NOT_UNIT_HERE")
        )
        result = self.engine.decide_region("one", 2, 5)
        self.assertEqual(result["decision"], "SUPPORTED_LOCAL")
        self.assertFalse(result["global_surface_promotion"])

    def test_two_supported_overlapping_hypotheses_remain_multiple(self):
        self.store.append_feedback(
            self.feedback("f1", 1, "one", 2, 5, "UNIT_HERE")
        )
        self.store.append_feedback(
            self.feedback("f2", 2, "one", 2, 4, "UNIT_HERE")
        )
        result = self.engine.decide_region("one", 2, 5)
        self.assertEqual(result["decision"], "MULTIPLE_SUPPORTED")
        self.assertEqual(result["supported_count"], 2)

    def test_conflict_is_not_hidden_by_another_supported_candidate(self):
        self.store.append_feedback(
            self.feedback("f1", 1, "one", 2, 5, "UNIT_HERE")
        )
        self.store.append_feedback(
            self.feedback("f2", 2, "one", 2, 4, "UNIT_HERE")
        )
        self.store.append_feedback(
            self.feedback("f3", 3, "one", 2, 4, "NOT_UNIT_HERE")
        )
        result = self.engine.decide_region("one", 2, 5)
        self.assertEqual(result["decision"], "CONFLICT")
        self.assertEqual(result["conflict_count"], 1)
        self.assertEqual(result["supported_count"], 1)

    def test_rejected_everywhere_is_not_claimed_as_a_global_negative_rule(self):
        self.store.append_feedback(
            self.feedback("f1", 1, "one", 2, 5, "NOT_UNIT_HERE")
        )
        self.store.append_feedback(
            self.feedback("f2", 2, "one", 2, 4, "NOT_UNIT_HERE")
        )
        self.store.append_feedback(
            self.feedback("f3", 3, "one", 4, 6, "NOT_UNIT_HERE")
        )
        result = self.engine.decide_region("one", 2, 5)
        self.assertEqual(result["decision"], "NO_SUPPORTED_CANDIDATE")
        self.assertEqual(result["rejected_count"], 3)
        self.assertFalse(result["global_surface_promotion"])

    def test_feedback_does_not_leak_to_same_surface_in_another_observation(self):
        self.store.append_feedback(
            self.feedback("f1", 1, "one", 2, 5, "UNIT_HERE")
        )
        other = self.store.occurrence_status("long", "two", 3, 6)
        self.assertEqual(other["status"], "UNREVIEWED")
        result = self.engine.decide_region("two", 3, 6)
        self.assertEqual(result["decision"], "UNKNOWN")

    def test_query_without_candidates_returns_unknown(self):
        result = self.engine.decide_region("one", 0, 2)
        self.assertEqual(result["decision"], "UNKNOWN")
        self.assertEqual(result["candidate_count"], 0)

    def test_invalid_region_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid in-range"):
            self.engine.decide_region("one", -1, 2)


if __name__ == "__main__":
    unittest.main()
