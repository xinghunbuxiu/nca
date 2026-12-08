import unittest

from experiments.run_segmentation03_multi_turn_inquiry import make_store
from nca.segmentation03_inquiry_policy import select_maximum_overlap_inquiry
from nca.segmentation03_interaction import Segmentation03Interaction, TeacherResponse


class Segmentation03InquiryRepeatGuardTests(unittest.TestCase):
    def test_same_occurrence_is_not_asked_again_after_unsure(self):
        interaction = Segmentation03Interaction(make_store())
        store = interaction.journal().store()
        first = select_maximum_overlap_inquiry(store, "q1")
        interaction.commit_inquiry(first.inquiry)
        interaction.submit_teacher_response(TeacherResponse(
            "r1", "q1", "UNSURE", "teacher", 1, "not enough evidence"
        ))
        next_selection = select_maximum_overlap_inquiry(
            store, "q2", prior_inquiries=interaction.inquiries()
        )
        self.assertEqual(next_selection.status, "ASK")
        self.assertNotEqual(next_selection.inquiry.candidate_id,
                            first.inquiry.candidate_id)

    def test_pending_inquiry_is_not_duplicated(self):
        interaction = Segmentation03Interaction(make_store())
        store = interaction.journal().store()
        first = select_maximum_overlap_inquiry(store, "q1")
        interaction.commit_inquiry(first.inquiry)
        next_selection = select_maximum_overlap_inquiry(
            store, "q2", prior_inquiries=interaction.inquiries()
        )
        self.assertNotEqual(next_selection.inquiry.candidate_id,
                            first.inquiry.candidate_id)

    def test_abstains_when_only_occurrence_was_already_asked(self):
        from nca.segmentation03_hypotheses import CandidateHypothesisStore
        from nca.segmentation03_interaction import Inquiry
        store = CandidateHypothesisStore({"obs": "abcdef"})
        store.add_occurrence("only", "obs", 1, 4, ["discovery"])
        prior = [{
            "inquiry_id": "q1", "candidate_id": "only",
            "observation_id": "obs", "start": 1, "end": 4,
            "evidence_ids": ["discovery"], "sequence": 1,
        }]
        result = select_maximum_overlap_inquiry(
            store, "q2", prior_inquiries=prior
        )
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.reason,
                         "ALL_UNRESOLVED_OCCURRENCES_ALREADY_ASKED")


if __name__ == "__main__":
    unittest.main()
