"""Compare no-inquiry and one-inquiry evidence-update throughput.

All teacher responses are controlled synthetic labels. This measures the
bookkeeping effect of receiving an occurrence-scoped answer, not question
semantic quality or autonomous learning.
"""
from copy import deepcopy

from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_inquiry_policy import select_maximum_overlap_inquiry
from nca.segmentation03_interaction import Segmentation03Interaction, TeacherResponse

OBSERVATIONS = {"opaque-case-01": "前文山海风铃后文"}
OCCURRENCES = (
    ("candidate-shf", "opaque-case-01", 2, 5, ("discover-shf",)),
    ("candidate-sh", "opaque-case-01", 2, 4, ("discover-sh",)),
    ("candidate-fl", "opaque-case-01", 4, 6, ("discover-fl",)),
)
REGION = ("opaque-case-01", 2, 6)


def make_store():
    store = CandidateHypothesisStore(OBSERVATIONS)
    for candidate_id, observation_id, start, end, evidence in OCCURRENCES:
        store.add_occurrence(candidate_id, observation_id, start, end, evidence)
    return store


def uncertainty_burden(store):
    # Conflict is uncertainty, not a resolved answer.
    unresolved = 0
    statuses = {}
    for row in store.occurrences():
        status = store.occurrence_status(
            row.candidate_id, row.observation_id, row.start, row.end
        )["status"]
        statuses[row.candidate_id] = status
        if status not in {"SUPPORTED_HERE", "REJECTED_HERE"}:
            unresolved += 1
    return unresolved, statuses


def main():
    no_inquiry = make_store()
    no_before, no_status_before = uncertainty_burden(no_inquiry)
    no_after, no_status_after = uncertainty_burden(no_inquiry)
    assert no_before == no_after == 3

    interaction = Segmentation03Interaction(make_store())
    before, before_status = uncertainty_burden(interaction.journal().store())
    selection = select_maximum_overlap_inquiry(
        interaction.journal().store(), "inquiry-001"
    )
    assert selection.status == "ASK"
    interaction.commit_inquiry(selection.inquiry)
    interaction.submit_teacher_response(TeacherResponse(
        "response-001", "inquiry-001", "UNIT_HERE",
        "controlled-synthetic-teacher", 1, "known fixture response",
    ))
    after, after_status = uncertainty_burden(interaction.journal().store())
    region = OccurrenceDecisionEngine(interaction.journal().store()).decide_region(*REGION)

    # UNKNOWN must not be counted as a positive or negative decision.
    unsure = Segmentation03Interaction(make_store())
    unsure_selection = select_maximum_overlap_inquiry(
        unsure.journal().store(), "unsure-inquiry"
    )
    unsure.commit_inquiry(unsure_selection.inquiry)
    unsure.submit_teacher_response(TeacherResponse(
        "unsure-response", "unsure-inquiry", "UNSURE",
        "controlled-synthetic-teacher", 1, "insufficient evidence",
    ))
    unsure_burden, unsure_status = uncertainty_burden(unsure.journal().store())

    assert before == 3 and after == 2
    assert after < no_after
    assert region["decision"] == "SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES"
    assert unsure_burden == 3
    assert list(unsure_status.values()).count("UNKNOWN") == 1

    print({
        "metric": "non_decisive_candidate_occurrence_count",
        "no_inquiry_before": no_before,
        "no_inquiry_after": no_after,
        "one_inquiry_before": before,
        "one_inquiry_after": after,
        "occurrences_made_decisive_by_one_answer": before - after,
        "relative_burden_reduction": round((before - after) / before, 4),
        "selected_candidate": selection.inquiry.candidate_id,
        "post_answer_region_decision": region["decision"],
        "post_answer_supported": region["supported_count"],
        "post_answer_unresolved": region["unresolved_count"],
        "unsure_burden_after_answer": unsure_burden,
        "unsure_candidate_statuses": unsure_status,
        "no_inquiry_statuses_unchanged": no_status_before == no_status_after,
        "teacher_answer_source": "CONTROLLED_SYNTHETIC_FIXTURE",
        "question_semantic_quality_measured": False,
        "autonomous_learning_claim": False,
        "final_heldout_accessed": False,
    })


if __name__ == "__main__":
    main()
