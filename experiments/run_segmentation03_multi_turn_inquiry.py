"""Multi-turn inquiry loop with a teacher-side synthetic answer oracle.

The selector never receives the answer map. The controlled teacher adapter
resolves one exact candidate occurrence per committed inquiry.
"""
from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_inquiry_policy import select_maximum_overlap_inquiry
from nca.segmentation03_interaction import Segmentation03Interaction, TeacherResponse

OBSERVATIONS = {"opaque-case-02": "前文山海风铃后文"}
ROWS = (
    ("candidate-shf", "opaque-case-02", 2, 5, ("discover-shf",)),
    ("candidate-sh", "opaque-case-02", 2, 4, ("discover-sh",)),
    ("candidate-fl", "opaque-case-02", 4, 6, ("discover-fl",)),
)
# Teacher-only fixture mapping. Never passed to selector or learner.
TEACHER_FIXTURE = {
    "candidate-shf": "UNIT_HERE",
    "candidate-sh": "NOT_UNIT_HERE",
    "candidate-fl": "NOT_UNIT_HERE",
}


def make_store():
    store = CandidateHypothesisStore(OBSERVATIONS)
    for row in ROWS:
        store.add_occurrence(*row)
    return store


def uncertainty_burden(store):
    burden = 0
    for row in store.occurrences():
        status = store.occurrence_status(
            row.candidate_id, row.observation_id, row.start, row.end
        )["status"]
        if status not in {"SUPPORTED_HERE", "REJECTED_HERE"}:
            burden += 1
    return burden


def main():
    no_inquiry = make_store()
    no_inquiry_before = uncertainty_burden(no_inquiry)
    no_inquiry_after = uncertainty_burden(no_inquiry)

    interaction = Segmentation03Interaction(make_store())
    before = uncertainty_burden(interaction.journal().store())
    asked = []
    decisions = []
    for index in range(1, 5):
        selection = select_maximum_overlap_inquiry(
            interaction.journal().store(), f"multi-inquiry-{index}",
            prior_inquiries=interaction.inquiries(),
        )
        if selection.status == "ABSTAIN":
            break
        inquiry = selection.inquiry
        assert inquiry.candidate_id not in asked
        interaction.commit_inquiry(inquiry)
        asked.append(inquiry.candidate_id)
        # This answer lookup belongs only to the synthetic teacher adapter.
        judgment = TEACHER_FIXTURE[inquiry.candidate_id]
        interaction.submit_teacher_response(TeacherResponse(
            f"multi-response-{index}", inquiry.inquiry_id, judgment,
            "teacher-only-synthetic-oracle", index,
            "controlled fixture answer",
        ))
        decision = OccurrenceDecisionEngine(
            interaction.journal().store()
        ).decide_region("opaque-case-02", 2, 6)
        decisions.append(decision["decision"])
        if decision["decision"] in {"SUPPORTED_LOCAL", "NO_SUPPORTED_CANDIDATE"}:
            break

    final_store = interaction.journal().store()
    after = uncertainty_burden(final_store)
    final_decision = OccurrenceDecisionEngine(final_store).decide_region(
        "opaque-case-02", 2, 6
    )
    assert asked == ["candidate-shf", "candidate-sh", "candidate-fl"]
    assert final_decision["decision"] == "SUPPORTED_LOCAL"
    assert before == 3 and after == 0
    assert no_inquiry_before == no_inquiry_after == 3
    assert len(interaction.inquiries()) == 3
    assert len(interaction.responses()) == 3

    print({
        "policy": "DETERMINISTIC_MAXIMUM_OVERLAP_MULTI_TURN",
        "no_inquiry_burden_before": no_inquiry_before,
        "no_inquiry_burden_after": no_inquiry_after,
        "multi_turn_burden_before": before,
        "multi_turn_burden_after": after,
        "relative_burden_reduction": round((before - after) / before, 4),
        "inquiry_count": len(asked),
        "candidate_inquiry_order": asked,
        "decision_after_each_answer": decisions,
        "final_region_decision": final_decision["decision"],
        "final_supported_count": final_decision["supported_count"],
        "final_rejected_count": final_decision["rejected_count"],
        "teacher_oracle_isolated_from_selector": True,
        "answer_source": "CONTROLLED_SYNTHETIC_FIXTURE",
        "question_semantic_quality_measured": False,
        "autonomous_learning_claim": False,
        "final_heldout_accessed": False,
    })


if __name__ == "__main__":
    main()
