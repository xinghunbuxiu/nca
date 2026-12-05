import unittest

from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_inquiry_policy import select_maximum_overlap_inquiry


class Segmentation03InquiryPolicyTests(unittest.TestCase):
    def test_selects_region_with_most_competing_overlaps(self):
        store = CandidateHypothesisStore({"obs-z": "abcdefghij"})
        store.add_occurrence("a", "obs-z", 0, 3, ["ev-a"])
        store.add_occurrence("b", "obs-z", 2, 6, ["ev-b"])
        store.add_occurrence("c", "obs-z", 4, 8, ["ev-c"])
        store.add_occurrence("d", "obs-z", 7, 10, ["ev-d"])
        selected = select_maximum_overlap_inquiry(store, "q-1")
        self.assertEqual(selected.status, "ASK")
        self.assertEqual(selected.competing_hypothesis_count, 3)
        self.assertEqual(selected.inquiry.candidate_id, "b")
        self.assertEqual((selected.inquiry.start, selected.inquiry.end), (2, 6))

    def test_ties_are_deterministic_by_opaque_id_and_span_not_insertion_order(self):
        def build(reverse):
            store = CandidateHypothesisStore({
                "z-id": "abcdef", "a-id": "abcdef",
            })
            rows = [
                ("z1", "z-id", 0, 3, ["z-e1"]),
                ("z2", "z-id", 2, 5, ["z-e2"]),
                ("a1", "a-id", 0, 3, ["a-e1"]),
                ("a2", "a-id", 2, 5, ["a-e2"]),
            ]
            for row in (reversed(rows) if reverse else rows):
                store.add_occurrence(*row)
            return store
        first = select_maximum_overlap_inquiry(build(False), "q")
        second = select_maximum_overlap_inquiry(build(True), "q")
        self.assertEqual(first.inquiry, second.inquiry)
        self.assertEqual(first.inquiry.observation_id, "a-id")

    def test_decisively_reviewed_occurrence_is_not_selected(self):
        store = CandidateHypothesisStore({"obs": "abcdef"})
        store.add_occurrence("a", "obs", 0, 3, ["ev-a"])
        store.add_occurrence("b", "obs", 2, 5, ["ev-b"])
        store.append_feedback(OccurrenceFeedback(
            "f1", 1, "obs", 0, 3, "UNIT_HERE", "reviewer", "resolved"
        ))
        selected = select_maximum_overlap_inquiry(store, "q")
        self.assertEqual(selected.status, "ASK")
        self.assertEqual(selected.inquiry.candidate_id, "b")

    def test_abstains_when_no_candidate_exists(self):
        result = select_maximum_overlap_inquiry(
            CandidateHypothesisStore({"obs": "abcdef"}), "q"
        )
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.reason, "NO_CANDIDATE_OCCURRENCES")

    def test_abstains_when_no_competing_overlap_exists(self):
        store = CandidateHypothesisStore({"obs": "abcdef"})
        store.add_occurrence("a", "obs", 0, 2, ["ev-a"])
        store.add_occurrence("b", "obs", 3, 5, ["ev-b"])
        result = select_maximum_overlap_inquiry(store, "q")
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.reason, "NO_COMPETING_OVERLAP_HYPOTHESES")

    def test_abstains_when_overlapping_candidates_have_no_evidence(self):
        store = CandidateHypothesisStore({"obs": "abcdef"})
        store.add_occurrence("a", "obs", 0, 3)
        store.add_occurrence("b", "obs", 2, 5)
        result = select_maximum_overlap_inquiry(store, "q")
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.reason, "NO_LOCAL_EVIDENCE_TO_GROUND_INQUIRY")

    def test_abstains_when_all_occurrences_have_decisive_evidence(self):
        store = CandidateHypothesisStore({"obs": "abcdef"})
        store.add_occurrence("a", "obs", 0, 3, ["ev-a"])
        store.add_occurrence("b", "obs", 2, 5, ["ev-b"])
        store.append_feedback(OccurrenceFeedback(
            "f1", 1, "obs", 0, 3, "UNIT_HERE", "reviewer", ""
        ))
        store.append_feedback(OccurrenceFeedback(
            "f2", 2, "obs", 2, 5, "NOT_UNIT_HERE", "reviewer", ""
        ))
        result = select_maximum_overlap_inquiry(store, "q")
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.reason, "ALL_CANDIDATE_OCCURRENCES_HAVE_DECISIVE_EVIDENCE")

    def test_rejects_empty_inquiry_id(self):
        with self.assertRaisesRegex(ValueError, "inquiry_id"):
            select_maximum_overlap_inquiry(CandidateHypothesisStore({"obs": "abc"}), "")


if __name__ == "__main__":
    unittest.main()
