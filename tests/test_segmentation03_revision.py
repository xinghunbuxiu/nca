import copy
import unittest

from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_revision import CandidateRevisionJournal


class Segmentation03RevisionJournalTests(unittest.TestCase):
    def setUp(self):
        observations = {
            "valid": "前文山海风后文",
            "cross": "前文山海风铃后文",
        }
        store = CandidateHypothesisStore(observations)
        store.add_occurrence("cand-shf", "valid", 2, 5, ["discover-valid"])
        store.add_occurrence("cand-shf", "cross", 2, 5, ["discover-cross"])
        store.add_occurrence("cand-sh", "cross", 2, 4, ["discover-overlap"])
        self.observations = observations
        self.journal = CandidateRevisionJournal(store)

    def event(self, event_id, sequence, oid, judgment):
        return OccurrenceFeedback(
            event_id, sequence, oid, 2, 5, judgment, "reviewer-A", "scoped review"
        )

    def test_feedback_revision_changes_only_the_exact_occurrence(self):
        revision = self.journal.append_feedback(
            "cand-shf", self.event("e1", 1, "valid", "UNIT_HERE")
        )
        self.assertEqual(revision["before_status"], "UNREVIEWED")
        self.assertEqual(revision["after_status"], "SUPPORTED_HERE")
        self.assertEqual(self.journal.store().occurrence_status(
            "cand-shf", "cross", 2, 5)["status"], "UNREVIEWED")

    def test_same_surface_can_be_context_dependent_after_two_revisions(self):
        self.journal.append_feedback("cand-shf", self.event("e1", 1, "valid", "UNIT_HERE"))
        self.journal.append_feedback("cand-shf", self.event("e2", 2, "cross", "NOT_UNIT_HERE"))
        status = self.journal.store().candidate_status("cand-shf")
        self.assertEqual(status["status"], "CONTEXT_DEPENDENT")
        self.assertEqual(status["occurrence_status_counts"], {
            "REJECTED_HERE": 1, "SUPPORTED_HERE": 1,
        })

    def test_conflicting_feedback_creates_new_revision_without_erasing_prior_one(self):
        first = self.journal.append_feedback(
            "cand-shf", self.event("e1", 1, "valid", "UNIT_HERE")
        )
        second = self.journal.append_feedback(
            "cand-shf", self.event("e2", 2, "valid", "NOT_UNIT_HERE")
        )
        self.assertEqual(first["after_status"], "SUPPORTED_HERE")
        self.assertEqual(second["before_status"], "SUPPORTED_HERE")
        self.assertEqual(second["after_status"], "CONFLICT")
        self.assertEqual(len(self.journal.revisions()), 2)
        self.assertEqual(self.journal.store().occurrence_status(
            "cand-shf", "valid", 2, 5)["evidence_event_ids"], ["e1", "e2"])

    def test_revision_chain_and_snapshot_restore_are_deterministic(self):
        self.journal.append_feedback("cand-shf", self.event("e1", 1, "valid", "UNIT_HERE"))
        self.journal.append_feedback("cand-shf", self.event("e2", 2, "cross", "NOT_UNIT_HERE"))
        snapshot = self.journal.snapshot()
        restored = CandidateRevisionJournal.restore(self.observations, snapshot)
        self.assertEqual(restored.snapshot(), snapshot)
        self.assertEqual(
            restored.store().candidate_status("cand-shf")["status"],
            "CONTEXT_DEPENDENT",
        )

    def test_feedback_order_is_preserved_not_silently_normalized(self):
        a = CandidateRevisionJournal.restore(self.observations, self.journal.snapshot())
        b = CandidateRevisionJournal.restore(self.observations, self.journal.snapshot())
        a.append_feedback("cand-shf", self.event("e1", 1, "valid", "UNIT_HERE"))
        a.append_feedback("cand-shf", self.event("e2", 2, "cross", "NOT_UNIT_HERE"))
        b.append_feedback("cand-shf", self.event("e1", 1, "cross", "NOT_UNIT_HERE"))
        b.append_feedback("cand-shf", self.event("e2", 2, "valid", "UNIT_HERE"))
        self.assertEqual(a.store().candidate_status("cand-shf")["status"], "CONTEXT_DEPENDENT")
        self.assertEqual(b.store().candidate_status("cand-shf")["status"], "CONTEXT_DEPENDENT")
        self.assertNotEqual(a.revisions(), b.revisions())

    def test_tampered_revision_is_rejected(self):
        self.journal.append_feedback("cand-shf", self.event("e1", 1, "valid", "UNIT_HERE"))
        tampered = copy.deepcopy(self.journal.snapshot())
        tampered["revisions"][0]["after_status"] = "REJECTED_HERE"
        with self.assertRaisesRegex(ValueError, "hash chain or replay state"):
            CandidateRevisionJournal.restore(self.observations, tampered)

    def test_revision_cannot_be_applied_to_unregistered_candidate_occurrence(self):
        event = OccurrenceFeedback(
            "e1", 1, "valid", 2, 4, "UNIT_HERE", "reviewer-A", ""
        )
        with self.assertRaisesRegex(ValueError, "unknown candidate occurrence"):
            self.journal.append_feedback("cand-shf", event)


if __name__ == "__main__":
    unittest.main()
