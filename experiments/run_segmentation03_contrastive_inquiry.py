"""Controlled S2 contrastive inquiry protocol demonstration.

Teacher choices are synthetic fixture answers. This runner validates evidence
bookkeeping and local scoping; it does not estimate natural-language question
quality or compare information-equivalent teacher workloads.
"""
from nca.segmentation03_contrastive_inquiry import (
    ContrastiveInquiry,
    ContrastiveInquiryProtocol,
    ContrastiveResponse,
    ContrastiveSpan,
    SegmentationAlternative,
)
from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_hypotheses import CandidateHypothesisStore


OBSERVATIONS = {"opaque-contrastive-case": "甲乙丙丁"}


def make_protocol():
    store = CandidateHypothesisStore(OBSERVATIONS)
    store.add_occurrence("whole", "opaque-contrastive-case", 0, 4, ["ev-whole"])
    store.add_occurrence("left", "opaque-contrastive-case", 0, 2, ["ev-left"])
    store.add_occurrence("right", "opaque-contrastive-case", 2, 4, ["ev-right"])
    return ContrastiveInquiryProtocol(store)


def make_inquiry(inquiry_id="s2-q1"):
    return ContrastiveInquiry(
        inquiry_id, "opaque-contrastive-case", 0, 4,
        "Which registered segmentation best explains this exact region?",
        (
            SegmentationAlternative("one-unit", (
                ContrastiveSpan("whole", 0, 4, ("ev-whole",)),
            )),
            SegmentationAlternative("two-units", (
                ContrastiveSpan("left", 0, 2, ("ev-left",)),
                ContrastiveSpan("right", 2, 4, ("ev-right",)),
            )),
        ),
        "two incompatible locally evidenced segmentations remain",
    )


def main():
    protocol = make_protocol()
    before = OccurrenceDecisionEngine(protocol.journal().store()).decide_region(
        "opaque-contrastive-case", 0, 4
    )
    committed = protocol.commit(make_inquiry())
    # The teacher adapter, not the question proposer, supplies this synthetic answer.
    response = protocol.respond(ContrastiveResponse(
        "s2-r1", "s2-q1", "one-unit", "synthetic-teacher-fixture", 1,
        "controlled hidden fixture choice",
    ))
    after = OccurrenceDecisionEngine(protocol.journal().store()).decide_region(
        "opaque-contrastive-case", 0, 4
    )
    restored = ContrastiveInquiryProtocol.restore(OBSERVATIONS, protocol.snapshot())

    assert before["decision"] == "UNKNOWN"
    assert after["decision"] == "SUPPORTED_LOCAL"
    assert after["supported_count"] == 1
    assert after["rejected_count"] == 2
    assert restored.snapshot() == protocol.snapshot()

    print({
        "strategy": "S2_CONTRASTIVE_INQUIRY",
        "registered_alternatives": len(committed["alternatives"]),
        "grounded_alternative_spans": sum(
            len(x["spans"]) for x in committed["alternatives"]
        ),
        "decision_before": before["decision"],
        "decision_after_synthetic_answer": after["decision"],
        "supported_occurrences": after["supported_count"],
        "rejected_occurrences": after["rejected_count"],
        "inquiry_digest_bound": response["inquiry_digest"] == committed["inquiry_digest"],
        "checkpoint_replay_identical": restored.snapshot() == protocol.snapshot(),
        "teacher_answer_source": "CONTROLLED_SYNTHETIC_FIXTURE",
        "information_equivalent_to_binary_inquiry": False,
        "natural_question_quality_measured": False,
        "autonomous_learning_claim": False,
        "final_heldout_accessed": False,
    })


if __name__ == "__main__":
    main()
