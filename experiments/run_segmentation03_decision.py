"""Exercise local decisions over overlapping hypotheses; no gold labels involved."""
from __future__ import annotations

import json

from nca.segmentation03_decision import OccurrenceDecisionEngine
from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore


def event(event_id, sequence, oid, start, end, judgment):
    return OccurrenceFeedback(
        event_id, sequence, oid, start, end, judgment,
        "synthetic-reviewer", "controlled decision protocol",
    )


def main():
    observations = {
        "scene-a": "前文山海风铃后文",
        "scene-b": "另一个山海风场景",
    }
    store = CandidateHypothesisStore(observations)
    store.add_occurrence("long", "scene-a", 2, 5, ["discover-long"])
    store.add_occurrence("short", "scene-a", 2, 4, ["discover-short"])
    store.add_occurrence("tail", "scene-a", 4, 6, ["discover-tail"])
    store.add_occurrence("long", "scene-b", 3, 6, ["discover-long-b"])
    engine = OccurrenceDecisionEngine(store)

    stages = []
    stages.append({
        "stage": "no_feedback",
        "result": engine.decide_region("scene-a", 2, 5),
    })
    store.append_feedback(event("f1", 1, "scene-a", 2, 5, "UNIT_HERE"))
    stages.append({
        "stage": "one_supported_two_unresolved",
        "result": engine.decide_region("scene-a", 2, 5),
    })
    store.append_feedback(event("f2", 2, "scene-a", 2, 4, "NOT_UNIT_HERE"))
    store.append_feedback(event("f3", 3, "scene-a", 4, 6, "NOT_UNIT_HERE"))
    stages.append({
        "stage": "one_supported_all_alternatives_rejected",
        "result": engine.decide_region("scene-a", 2, 5),
    })
    store.append_feedback(event("f4", 4, "scene-a", 2, 5, "NOT_UNIT_HERE"))
    stages.append({
        "stage": "same_occurrence_conflict",
        "result": engine.decide_region("scene-a", 2, 5),
    })
    stages.append({
        "stage": "same_surface_other_context",
        "result": engine.decide_region("scene-b", 3, 6),
    })

    multiple = CandidateHypothesisStore({"multi": "甲乙丙丁"})
    multiple.add_occurrence("ab", "multi", 0, 2, ["ab-e"])
    multiple.add_occurrence("bc", "multi", 1, 3, ["bc-e"])
    multiple.append_feedback(event("m1", 1, "multi", 0, 2, "UNIT_HERE"))
    multiple.append_feedback(event("m2", 2, "multi", 1, 3, "UNIT_HERE"))
    stages.append({
        "stage": "multiple_overlapping_supported",
        "result": OccurrenceDecisionEngine(multiple).decide_region("multi", 0, 3),
    })

    decisions = {row["stage"]: row["result"]["decision"] for row in stages}
    expected = {
        "no_feedback": "UNKNOWN",
        "one_supported_two_unresolved": "SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES",
        "one_supported_all_alternatives_rejected": "SUPPORTED_LOCAL",
        "same_occurrence_conflict": "CONFLICT",
        "same_surface_other_context": "UNKNOWN",
        "multiple_overlapping_supported": "MULTIPLE_SUPPORTED",
    }
    if decisions != expected:
        raise AssertionError({"expected": expected, "actual": decisions})

    print(json.dumps({
        "experiment": "NCA-3.0-SEGMENTATION-03-OCCURRENCE-DECISION-01",
        "classification": "explicit_evidence_scoped_decision_protocol",
        "stages": stages,
        "all_expected_decisions": decisions == expected,
        "global_surface_promotion": False,
        "gold_labels_accessed": False,
        "final_heldout_status": "NOT_USED",
        "limitations": [
            "All judgments are explicit synthetic feedback; the engine does not infer their correctness.",
            "The decision is local to one observation and overlapping candidate spans.",
            "This does not evaluate segmentation accuracy or semantic understanding.",
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
