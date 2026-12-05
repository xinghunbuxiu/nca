"""SEGMENTATION-05 controlled source-noise and disagreement stress test.

All source responses are explicitly injected synthetic events. This runner tests
what evidence states can and cannot be inferred; it does not estimate real
teacher reliability or linguistic truth.
"""
from __future__ import annotations

from nca.segmentation03_feedback import OccurrenceFeedback, OccurrenceFeedbackLedger
from nca.segmentation05_source_consensus import audit_occurrence_evidence


def _scenario(name, judgments):
    ledger = OccurrenceFeedbackLedger({"opaque-observation": "甲乙丙丁"})
    for index, (source, judgment) in enumerate(judgments, start=1):
        ledger.append(OccurrenceFeedback(
            event_id=f"{name}-event-{index}",
            sequence=index,
            observation_id="opaque-observation",
            start=0,
            end=2,
            judgment=judgment,
            source_id=source,
            reason="predeclared synthetic response condition",
        ))
    return audit_occurrence_evidence(ledger.events(), "opaque-observation", 0, 2)


def main():
    scenarios = {
        "single_source_correct_or_wrong_unknown_to_learner": _scenario(
            "single", [("source-A", "UNIT_HERE")]),
        "same_source_repeats": _scenario(
            "repeat", [("source-A", "UNIT_HERE"), ("source-A", "UNIT_HERE")]),
        "independent_agreement": _scenario(
            "agree", [("source-A", "UNIT_HERE"), ("source-B", "UNIT_HERE")]),
        "cross_source_disagreement": _scenario(
            "conflict", [("source-A", "UNIT_HERE"), ("source-B", "NOT_UNIT_HERE")]),
        "unsure_only": _scenario(
            "unsure", [("source-A", "UNSURE")]),
    }
    print({
        "experiment": "SEGMENTATION-05-SOURCE-NOISE-STRESS-GATE-01",
        "scenarios": scenarios,
        "response_source": "predeclared synthetic event streams",
        "source_reliability_learned": False,
        "truth_inferred_from_consensus": False,
        "majority_vote_used": False,
        "autonomous_learning_claim": False,
    })


if __name__ == "__main__":
    main()
