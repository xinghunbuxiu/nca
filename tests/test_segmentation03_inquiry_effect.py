import unittest

from experiments.run_segmentation03_inquiry_effect import (
    make_store, uncertainty_burden,
)
from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_inquiry_policy import select_maximum_overlap_inquiry
from nca.segmentation03_interaction import Segmentation03Interaction, TeacherResponse


class Segmentation03InquiryEffectTests(unittest.TestCase):
    def test_no_inquiry_does_not_change_uncertainty_burden(self):
        store = make_store()
        before, _ = uncertainty_burden(store)
        after, _ = uncertainty_burden(store)
        self.assertEqual(before, 3)
        self.assertEqual(after, before)

    def test_one_grounded_answer_resolves_only_one_occurrence(self):
        interaction = Segmentation03Interaction(make_store())
        before, _ = uncertainty_burden(interaction.journal().store())
        selection = select_maximum_overlap_inquiry(
            interaction.journal().store(), "q1"
        )
        interaction.commit_inquiry(selection.inquiry)
        interaction.submit_teacher_response(TeacherResponse(
            "r1", "q1", "UNIT_HERE", "synthetic", 1, "controlled"
        ))
        after, statuses = uncertainty_burden(interaction.journal().store())
        self.assertEqual((before, after), (3, 2))
        self.assertEqual(list(statuses.values()).count("SUPPORTED_HERE"), 1)
        decision = OccurrenceDecisionEngine(
            interaction.journal().store()
        ).decide_region("opaque-case-01", 2, 6)
        self.assertEqual(decision["decision"],
                         "SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES")

    def test_unsure_does_not_reduce_uncertainty(self):
        interaction = Segmentation03Interaction(make_store())
        selection = select_maximum_overlap_inquiry(
            interaction.journal().store(), "q1"
        )
        interaction.commit_inquiry(selection.inquiry)
        interaction.submit_teacher_response(TeacherResponse(
            "r1", "q1", "UNSURE", "synthetic", 1, "cannot decide"
        ))
        burden, statuses = uncertainty_burden(interaction.journal().store())
        self.assertEqual(burden, 3)
        self.assertEqual(list(statuses.values()).count("UNKNOWN"), 1)

    def test_conflict_is_not_miscounted_as_resolution(self):
        interaction = Segmentation03Interaction(make_store())
        selection = select_maximum_overlap_inquiry(
            interaction.journal().store(), "q1"
        )
        interaction.commit_inquiry(selection.inquiry)
        interaction.submit_teacher_response(TeacherResponse(
            "r1", "q1", "UNIT_HERE", "synthetic", 1, "first"
        ))
        # A second inquiry to the same occurrence records the contradictory view.
        from nca.segmentation03_interaction import Inquiry
        first = selection.inquiry
        interaction.commit_inquiry(Inquiry(
            "q2", first.candidate_id, first.observation_id, first.start, first.end,
            first.question_kind, first.question, first.alternatives,
            "contradictory evidence requires review", first.evidence_ids,
        ))
        interaction.submit_teacher_response(TeacherResponse(
            "r2", "q2", "NOT_UNIT_HERE", "synthetic", 2, "contradiction"
        ))
        burden, statuses = uncertainty_burden(interaction.journal().store())
        self.assertEqual(burden, 3)
        self.assertEqual(list(statuses.values()).count("CONFLICT"), 1)


if __name__ == "__main__":
    unittest.main()
