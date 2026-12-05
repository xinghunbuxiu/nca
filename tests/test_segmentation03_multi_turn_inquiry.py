import unittest

from experiments.run_segmentation03_multi_turn_inquiry import (
    TEACHER_FIXTURE, make_store, uncertainty_burden,
)
from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_inquiry_policy import select_maximum_overlap_inquiry
from nca.segmentation03_interaction import Segmentation03Interaction, TeacherResponse


class Segmentation03MultiTurnInquiryTests(unittest.TestCase):
    def test_repeated_inquiry_resolves_local_region_without_global_promotion(self):
        interaction = Segmentation03Interaction(make_store())
        initial = uncertainty_burden(interaction.journal().store())
        asked = []
        decisions = []
        for index in range(1, 4):
            selected = select_maximum_overlap_inquiry(
                interaction.journal().store(), f"q-{index}",
                prior_inquiries=interaction.inquiries(),
            )
            self.assertEqual(selected.status, "ASK")
            inquiry = selected.inquiry
            self.assertNotIn(inquiry.candidate_id, asked)
            interaction.commit_inquiry(inquiry)
            asked.append(inquiry.candidate_id)
            interaction.submit_teacher_response(TeacherResponse(
                f"r-{index}", inquiry.inquiry_id,
                TEACHER_FIXTURE[inquiry.candidate_id], "synthetic-teacher",
                index, "controlled answer",
            ))
            decisions.append(OccurrenceDecisionEngine(
                interaction.journal().store()
            ).decide_region("opaque-case-02", 2, 6)["decision"])
        final_store = interaction.journal().store()
        final = OccurrenceDecisionEngine(final_store).decide_region(
            "opaque-case-02", 2, 6
        )
        self.assertEqual(initial, 3)
        self.assertEqual(uncertainty_burden(final_store), 0)
        self.assertEqual(asked, [
            "candidate-shf", "candidate-sh", "candidate-fl"
        ])
        self.assertEqual(decisions, [
            "SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES",
            "SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES",
            "SUPPORTED_LOCAL",
        ])
        self.assertEqual(final["decision"], "SUPPORTED_LOCAL")
        self.assertFalse(final["global_surface_promotion"])

    def test_no_inquiry_baseline_remains_unknown(self):
        store = make_store()
        before = uncertainty_burden(store)
        after = uncertainty_burden(store)
        decision = OccurrenceDecisionEngine(store).decide_region(
            "opaque-case-02", 2, 6
        )
        self.assertEqual((before, after), (3, 3))
        self.assertEqual(decision["decision"], "UNKNOWN")

    def test_policy_abstains_after_all_candidates_are_decisive(self):
        interaction = Segmentation03Interaction(make_store())
        for index, candidate_id in enumerate(
            ["candidate-shf", "candidate-sh", "candidate-fl"], 1
        ):
            selected = select_maximum_overlap_inquiry(
                interaction.journal().store(), f"q-{index}",
                prior_inquiries=interaction.inquiries(),
            )
            self.assertEqual(selected.inquiry.candidate_id, candidate_id)
            interaction.commit_inquiry(selected.inquiry)
            interaction.submit_teacher_response(TeacherResponse(
                f"r-{index}", selected.inquiry.inquiry_id,
                TEACHER_FIXTURE[candidate_id], "synthetic-teacher",
                index, "controlled answer",
            ))
        stopped = select_maximum_overlap_inquiry(
            interaction.journal().store(), "q-after-resolved"
        )
        self.assertEqual(stopped.status, "ABSTAIN")
        self.assertEqual(stopped.reason,
                         "ALL_CANDIDATE_OCCURRENCES_HAVE_DECISIVE_EVIDENCE")


if __name__ == "__main__":
    unittest.main()
