"""Controlled inquiry -> teacher answer -> evidence revision demonstration."""
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_interaction import Inquiry, Segmentation03Interaction, TeacherResponse


def main():
    observations = {
        "train-valid": "前文山海风后文",
        "train-cross": "前文山海风铃后文",
    }
    store = CandidateHypothesisStore(observations)
    store.add_occurrence("cand-shf", "train-valid", 2, 5, ["discover-valid"])
    store.add_occurrence("cand-shf", "train-cross", 2, 5, ["discover-cross"])
    store.add_occurrence("cand-sh", "train-cross", 2, 4, ["discover-overlap"])
    interaction = Segmentation03Interaction(store)

    inquiry = Inquiry(
        "inquiry-001", "cand-shf", "train-valid", 2, 5, "UNIT_BOUNDARY",
        "Should this exact span be one reusable expression in this occurrence?",
        ("UNIT_HERE", "NOT_UNIT_HERE", "UNSURE"),
        "two overlapping hypotheses remain unresolved", ("discover-valid",),
    )
    committed = interaction.commit_inquiry(inquiry)
    response = interaction.submit_teacher_response(TeacherResponse(
        "teacher-response-001", "inquiry-001", "UNIT_HERE",
        "controlled-teacher-fixture", 1, "synthetic public feedback",
    ))
    local = interaction.journal().store().occurrence_status(
        "cand-shf", "train-valid", 2, 5)
    other = interaction.journal().store().occurrence_status(
        "cand-shf", "train-cross", 2, 5)
    restored = Segmentation03Interaction.restore(observations, interaction.snapshot())
    assert local["status"] == "SUPPORTED_HERE"
    assert other["status"] == "UNREVIEWED"
    assert restored.snapshot() == interaction.snapshot()
    print({
        "inquiry_committed_before_response": committed["sequence"] == 1,
        "inquiry_digest_bound": response["inquiry_digest"] == committed["inquiry_digest"],
        "answered_occurrence_status": local["status"],
        "other_context_status": other["status"],
        "revision_count": len(interaction.journal().revisions()),
        "checkpoint_replay_identical": restored.snapshot() == interaction.snapshot(),
        "final_heldout_accessed": False,
        "semantic_learning_claim": False,
    })


if __name__ == "__main__":
    main()
