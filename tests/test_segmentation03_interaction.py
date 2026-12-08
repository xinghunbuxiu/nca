import copy
import unittest

from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_interaction import (
    Inquiry, Segmentation03Interaction, TeacherResponse,
)


class Segmentation03InteractionTests(unittest.TestCase):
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
        self.interaction = Segmentation03Interaction(store)

    def inquiry(self, inquiry_id="q1", oid="valid", candidate="cand-shf",
                evidence=("discover-valid",), start=2, end=5):
        return Inquiry(
            inquiry_id, candidate, oid, start, end, "UNIT_BOUNDARY",
            "Should this exact span be one reusable expression in this occurrence?",
            ("UNIT_HERE", "NOT_UNIT_HERE", "UNSURE"),
            "overlapping candidate hypotheses remain unresolved", evidence,
        )

    def response(self, response_id="r1", inquiry_id="q1", judgment="UNIT_HERE",
                 sequence=1):
        return TeacherResponse(response_id, inquiry_id, judgment,
                               "teacher-fixture", sequence, "controlled response")

    def test_inquiry_is_committed_before_response_and_response_updates_exact_occurrence(self):
        with self.assertRaisesRegex(ValueError, "previously committed"):
            self.interaction.submit_teacher_response(self.response())
        committed = self.interaction.commit_inquiry(self.inquiry())
        self.assertEqual(committed["sequence"], 1)
        response = self.interaction.submit_teacher_response(self.response())
        self.assertEqual(response["inquiry_digest"], committed["inquiry_digest"])
        store = self.interaction.journal().store()
        self.assertEqual(store.occurrence_status("cand-shf", "valid", 2, 5)["status"],
                         "SUPPORTED_HERE")
        self.assertEqual(store.occurrence_status("cand-shf", "cross", 2, 5)["status"],
                         "UNREVIEWED")

    def test_same_surface_remains_context_scoped(self):
        self.interaction.commit_inquiry(self.inquiry())
        self.interaction.submit_teacher_response(self.response())
        self.interaction.commit_inquiry(self.inquiry(
            "q2", "cross", "cand-shf", ("discover-cross",)))
        self.interaction.submit_teacher_response(
            self.response("r2", "q2", "NOT_UNIT_HERE", 2))
        self.assertEqual(self.interaction.journal().store().candidate_status(
            "cand-shf")["status"], "CONTEXT_DEPENDENT")

    def test_conflicting_response_is_preserved_as_new_evidence(self):
        self.interaction.commit_inquiry(self.inquiry())
        self.interaction.submit_teacher_response(self.response())
        self.interaction.commit_inquiry(self.inquiry("q2"))
        self.interaction.submit_teacher_response(
            self.response("r2", "q2", "NOT_UNIT_HERE", 2))
        status = self.interaction.journal().store().occurrence_status(
            "cand-shf", "valid", 2, 5)
        self.assertEqual(status["status"], "CONFLICT")
        self.assertEqual(status["evidence_event_ids"], ["r1", "r2"])

    def test_unsure_remains_unknown(self):
        self.interaction.commit_inquiry(self.inquiry())
        self.interaction.submit_teacher_response(
            self.response(judgment="UNSURE"))
        self.assertEqual(self.interaction.journal().store().occurrence_status(
            "cand-shf", "valid", 2, 5)["status"], "UNKNOWN")

    def test_rejects_duplicate_inquiry_and_response_ids(self):
        self.interaction.commit_inquiry(self.inquiry())
        with self.assertRaisesRegex(ValueError, "unique"):
            self.interaction.commit_inquiry(self.inquiry())
        self.interaction.submit_teacher_response(self.response())
        self.interaction.commit_inquiry(self.inquiry("q2"))
        with self.assertRaisesRegex(ValueError, "unique"):
            self.interaction.submit_teacher_response(
                self.response("r1", "q2", "NOT_UNIT_HERE", 2))

    def test_rejects_wrong_occurrence_evidence_and_invalid_spans(self):
        with self.assertRaisesRegex(ValueError, "exact candidate occurrence"):
            self.interaction.commit_inquiry(self.inquiry(evidence=("discover-cross",)))
        with self.assertRaises(ValueError):
            self.interaction.commit_inquiry(self.inquiry(start=-1))
        with self.assertRaises(ValueError):
            self.interaction.commit_inquiry(self.inquiry(oid="missing"))

    def test_rejects_wrong_response_binding_and_invalid_payloads(self):
        self.interaction.commit_inquiry(self.inquiry())
        with self.assertRaisesRegex(ValueError, "previously committed"):
            self.interaction.submit_teacher_response(self.response(
                inquiry_id="another-occurrence"))
        with self.assertRaisesRegex(ValueError, "judgment"):
            self.interaction.submit_teacher_response(self.response(judgment="GOLD"))
        with self.assertRaisesRegex(ValueError, "sequence"):
            self.interaction.submit_teacher_response(self.response(sequence=3))

    def test_snapshot_restore_and_tamper_detection(self):
        self.interaction.commit_inquiry(self.inquiry())
        self.interaction.submit_teacher_response(self.response())
        snapshot = self.interaction.snapshot()
        restored = Segmentation03Interaction.restore(self.observations, snapshot)
        self.assertEqual(restored.snapshot(), snapshot)
        tampered = copy.deepcopy(snapshot)
        tampered["responses"][0]["inquiry_digest"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest|binding"):
            Segmentation03Interaction.restore(self.observations, tampered)

    def test_response_cannot_answer_another_occurrence(self):
        self.interaction.commit_inquiry(self.inquiry())
        snapshot = self.interaction.snapshot()
        # Response must remain bound to the exact inquiry's source occurrence.
        bad = TeacherResponse("r1", "q1", "UNIT_HERE", "teacher-fixture", 1)
        self.interaction.submit_teacher_response(bad)
        self.assertEqual(self.interaction.journal().store().occurrence_status(
            "cand-shf", "valid", 2, 5)["status"], "SUPPORTED_HERE")
        self.assertEqual(self.interaction.journal().store().occurrence_status(
            "cand-shf", "cross", 2, 5)["status"], "UNREVIEWED")


if __name__ == "__main__":
    unittest.main()
