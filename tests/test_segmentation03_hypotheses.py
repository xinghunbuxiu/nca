import unittest

from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore


class Segmentation03CandidateHypothesisStoreTests(unittest.TestCase):
    def setUp(self):
        self.observations = {
            "valid": "前文山海风后文",
            "cross": "前文山海风铃后文",
        }
        self.store = CandidateHypothesisStore(self.observations)
        self.store.add_occurrence("cand-shf", "valid", 2, 5, ["discover-1"])
        self.store.add_occurrence("cand-shf", "cross", 2, 5, ["discover-2"])
        # A nested/overlapping candidate remains independently represented.
        self.store.add_occurrence("cand-sh", "cross", 2, 4, ["discover-3"])

    def event(self, event_id, sequence, oid, start, end, judgment):
        return OccurrenceFeedback(
            event_id, sequence, oid, start, end, judgment, "reviewer-A", "context review"
        )

    def test_feedback_updates_only_the_referenced_occurrence(self):
        self.store.append_feedback(self.event("e1", 1, "valid", 2, 5, "UNIT_HERE"))
        valid = self.store.occurrence_status("cand-shf", "valid", 2, 5)
        cross = self.store.occurrence_status("cand-shf", "cross", 2, 5)
        self.assertEqual(valid["status"], "SUPPORTED_HERE")
        self.assertEqual(cross["status"], "UNREVIEWED")
        self.assertEqual(self.store.candidate_status("cand-shf")["status"],
                         "HAS_SUPPORTED_OCCURRENCE")

    def test_same_surface_can_remain_context_dependent(self):
        self.store.append_feedback(self.event("e1", 1, "valid", 2, 5, "UNIT_HERE"))
        self.store.append_feedback(self.event("e2", 2, "cross", 2, 5, "NOT_UNIT_HERE"))
        self.assertEqual(self.store.candidate_status("cand-shf")["status"],
                         "CONTEXT_DEPENDENT")

    def test_conflict_is_preserved_without_deleting_candidate_evidence(self):
        self.store.append_feedback(self.event("e1", 1, "valid", 2, 5, "UNIT_HERE"))
        self.store.append_feedback(self.event("e2", 2, "valid", 2, 5, "NOT_UNIT_HERE"))
        result = self.store.occurrence_status("cand-shf", "valid", 2, 5)
        self.assertEqual(result["status"], "CONFLICT")
        self.assertEqual(result["evidence_event_ids"], ["e1", "e2"])
        self.assertEqual(result["discovery_evidence_ids"], ["discover-1"])
        self.assertEqual(len(self.store.occurrences("cand-shf")), 2)

    def test_unsure_remains_unknown(self):
        self.store.append_feedback(self.event("e1", 1, "valid", 2, 5, "UNSURE"))
        self.assertEqual(self.store.occurrence_status(
            "cand-shf", "valid", 2, 5)["status"], "UNKNOWN")

    def test_overlapping_candidate_hypotheses_are_not_collapsed(self):
        self.assertEqual(len(self.store.occurrences()), 3)
        self.assertEqual(self.store.occurrences()[1].start, 2)
        self.assertEqual(self.store.occurrences()[1].end, 5)
        self.assertEqual(self.store.occurrences()[2].end, 4)

    def test_feedback_cannot_target_unregistered_candidate_span(self):
        with self.assertRaisesRegex(ValueError, "registered candidate occurrence"):
            self.store.append_feedback(self.event("e1", 1, "valid", 2, 4, "UNIT_HERE"))

    def test_snapshot_restore_preserves_candidates_overlaps_and_event_history(self):
        self.store.append_feedback(self.event("e1", 1, "valid", 2, 5, "UNIT_HERE"))
        self.store.append_feedback(self.event("e2", 2, "cross", 2, 5, "NOT_UNIT_HERE"))
        restored = CandidateHypothesisStore.restore(self.observations, self.store.snapshot())
        self.assertEqual(restored.snapshot(), self.store.snapshot())
        self.assertEqual(restored.candidate_status("cand-shf")["status"],
                         "CONTEXT_DEPENDENT")
        self.assertEqual(len(restored.occurrences()), 3)

    def test_restore_rejects_feedback_without_candidate_occurrence(self):
        snapshot = self.store.snapshot()
        snapshot["feedback"]["events"] = [{
            "event_id": "e1", "sequence": 1, "observation_id": "valid",
            "start": 2, "end": 4, "judgment": "UNIT_HERE",
            "source_id": "reviewer-A", "reason": "",
        }]
        with self.assertRaisesRegex(ValueError, "unregistered candidate"):
            CandidateHypothesisStore.restore(self.observations, snapshot)


if __name__ == "__main__":
    unittest.main()
