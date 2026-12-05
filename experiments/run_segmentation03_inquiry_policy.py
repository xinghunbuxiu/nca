"""Measure the deterministic maximum-overlap inquiry-selection baseline."""
from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_inquiry_policy import select_maximum_overlap_inquiry


def main():
    store = CandidateHypothesisStore({"opaque-b": "前文山海风后文", "opaque-a": "前文山海风铃后文"})
    store.add_occurrence("shf-valid", "opaque-b", 2, 5, ["discover-valid"])
    store.add_occurrence("shf-cross", "opaque-a", 2, 5, ["discover-cross"])
    store.add_occurrence("sh-overlap", "opaque-a", 2, 4, ["discover-overlap"])
    store.add_occurrence("fengling", "opaque-a", 4, 6, ["discover-fengling"])

    selected = select_maximum_overlap_inquiry(store, "baseline-inquiry-001")
    assert selected.status == "ASK"
    assert selected.inquiry.observation_id == "opaque-a"
    assert selected.competing_hypothesis_count == 3

    # A second store with no competing hypotheses must abstain.
    isolated = CandidateHypothesisStore({"opaque-c": "单独候选"})
    isolated.add_occurrence("single", "opaque-c", 0, 2, ["discover-single"])
    abstained = select_maximum_overlap_inquiry(isolated, "baseline-inquiry-002")
    assert abstained.status == "ABSTAIN"

    print({
        "policy": "DETERMINISTIC_MAXIMUM_OVERLAP",
        "selected_observation_id": selected.inquiry.observation_id,
        "selected_candidate_id": selected.inquiry.candidate_id,
        "competing_hypothesis_count": selected.competing_hypothesis_count,
        "abstention_case": abstained.reason,
        "answer_generated": False,
        "gold_accessed": False,
        "final_heldout_accessed": False,
        "semantic_learning_claim": False,
    })


if __name__ == "__main__":
    main()
