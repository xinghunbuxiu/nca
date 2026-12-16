"""Prototype 116: separate query-driven rehearsal from evidential change."""
from __future__ import annotations
import json
from nca.learning_understanding import LearningUnderstandingSystem

def _semantic_signature(answer: dict) -> dict:
    """Meaning-bearing answer fields; generated event IDs are intentionally excluded."""
    return {key: answer.get(key) for key in (
        "status", "answer", "subject", "relation", "object", "polarity", "proofs",
        "epistemic_status", "evidence_assessment", "retrieved_knowledge_event_ids",
        "knowledge_event_ids", "premise_input_event_ids",
    )}

def run_experiment(repetitions: int = 3) -> dict:
    if not isinstance(repetitions, int) or isinstance(repetitions, bool) or repetitions < 1:
        raise ValueError("repetitions must be a positive integer")
    system = LearningUnderstandingSystem(individual_id="prototype-116")
    system.learning.learn("猫属于动物。", source_id="book-A")
    system.learning.learn("猫属于动物。", source_id="book-B")
    fact = system.knowledge.facts[0]
    initial_assessment = system.learning.evidence_assessment_for(fact)
    def ids(event_name):
        return tuple(sorted(event.event_id for event in system.ledger.events
                            if event.event_type.value == event_name))
    initial_origin_ids, initial_input_ids = ids("SOURCE_ORIGIN"), ids("INPUT")
    initial_candidate_ids = ids("KNOWLEDGE_CANDIDATE")
    initial_revision = system.learning.revision_for(fact)
    answers, retrieval_counts, accessibility = [], [], []
    for _ in range(repetitions):
        answer = system.understanding.answer_question("猫属于动物吗？")
        answers.append(_semantic_signature(answer))
        retrieval_counts.append({trace.event_id: trace.retrieval_count
                                 for trace in system.learning.memory_accessibility.traces})
        accessibility.append({
            trace.event_id: round(system.learning.memory_accessibility.accessibility(
                trace.event_id, tick=system.cognitive_time.current_tick), 8)
            for trace in system.learning.memory_accessibility.traces
        })
    final_assessment = system.learning.evidence_assessment_for(fact)
    retrieval_events = [event for event in system.ledger.events
                        if event.event_type.value == "MEMORY_RETRIEVAL"]
    return {
        "experiment": "NCA prototype 116 query rehearsal versus evidence",
        "repetitions": repetitions,
        "query_semantics_stable": all(answer == answers[0] for answer in answers[1:]),
        "query_retrieved_candidate_ids": [a["retrieved_knowledge_event_ids"] for a in answers],
        "retrieval_counts_by_query": retrieval_counts,
        "accessibility_by_query": accessibility,
        "retrieval_event_count": len(retrieval_events),
        "retrieval_parent_candidate_ids": [list(e.parent_event_ids) for e in retrieval_events],
        "retrieval_events_have_no_declared_external_origins": all(
            "evidence_origin_event_ids" not in e.payload
            and "external_evidence_origin_event_ids" not in e.payload for e in retrieval_events),
        "source_origin_ids_unchanged": initial_origin_ids == ids("SOURCE_ORIGIN"),
        "input_ids_unchanged": initial_input_ids == ids("INPUT"),
        "knowledge_candidate_ids_unchanged": initial_candidate_ids == ids("KNOWLEDGE_CANDIDATE"),
        "evidence_status_before": initial_assessment.status.value,
        "evidence_status_after": final_assessment.status.value,
        "evidence_groups_before": sorted(g.dependence_group for g in initial_assessment.groups),
        "evidence_groups_after": sorted(g.dependence_group for g in final_assessment.groups),
        "knowledge_revision_unchanged": initial_revision == system.learning.revision_for(fact),
        "integrity_valid": system.validate_integrity()["valid"],
        "interpretation": (
            "Understanding queries perform associative retrieval and record retrieval events. "
            "Those events can rehearse encoded candidates and change accessibility, but they "
            "must not create source origins, inputs, knowledge candidates, or independent "
            "evidence groups. This is a property of the current deterministic prototype, "
            "not a claim about biological memory."
        ),
    }

if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
