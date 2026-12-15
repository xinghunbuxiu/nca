"""Prototype 103: keep new learning independent from rehearsal-biased recall.

Two competing location claims share a subject/relation cue. One is rehearsed,
then an explicit new input is learned. The experiment checks that recall
accessibility affects retrieval traces only and is not silently copied into the
new input, candidate fact, or evidence-origin lineage.
"""
from __future__ import annotations

from typing import Any

from nca.episode_memory import EpisodeEventType, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem


def run_experiment() -> dict[str, Any]:
    system = LearningUnderstandingSystem(individual_id="prototype-103-individual")
    learning = system.learning

    green = learning.learn("杯子位于厨房。", source_id="observation-green")
    office = learning.learn("杯子位于办公室。", source_id="observation-office")
    cue = ("杯子", "位于")

    before = learning.memory_accessibility.retrieve_associative(
        cue, tick=system.cognitive_time.current_tick, limit=10
    )
    before_order = [candidate.event_id for candidate in before]

    # Rehearse only the kitchen candidate; this must not edit either input.
    learning.memory_accessibility.recall(
        green.knowledge_event_id,
        tick=system.cognitive_time.current_tick,
        cue_signature=cue,
        cue_strength=0.25,
    )
    after = learning.memory_accessibility.retrieve_associative(
        cue, tick=system.cognitive_time.current_tick, limit=10
    )
    after_order = [candidate.event_id for candidate in after]

    # A genuinely new declarative input is supplied after the recall event.
    new_input = learning.learn("杯子位于书房。", source_id="new-observation-study")

    input_event = system.ledger.get(new_input.input_event_id)
    candidate_event = system.ledger.get(new_input.knowledge_event_id)
    source_origin_id = input_event.payload["source_origin_event_id"]
    source_origin = system.ledger.get(source_origin_id)
    recall_event = next(
        event for event in system.ledger.events
        if event.event_type is EpisodeEventType.MEMORY_RETRIEVAL
        and event.payload.get("retrieved_event_id") == green.knowledge_event_id
    )

    def fact_text(event):
        fact = event.payload["fact"]
        return (fact["subject"], fact["relation"], fact["object"], fact["polarity"])

    return {
        "experiment": "NCA prototype 103 recall-learning boundary under rehearsal bias",
        "before_candidate_order": before_order,
        "after_candidate_order": after_order,
        "rehearsed_candidate_retrieval_count": next(
            trace.retrieval_count for trace in learning.memory_accessibility.traces
            if trace.event_id == green.knowledge_event_id
        ),
        "unrehearsed_candidate_retrieval_count": next(
            trace.retrieval_count for trace in learning.memory_accessibility.traces
            if trace.event_id == office.knowledge_event_id
        ),
        "original_input_texts_unchanged": (
            system.ledger.get(green.input_event_id).payload["raw_content"] == "杯子位于厨房。"
            and system.ledger.get(office.input_event_id).payload["raw_content"] == "杯子位于办公室。"
        ),
        "new_input_text": input_event.payload["raw_content"],
        "new_candidate_fact": fact_text(candidate_event),
        "new_source_is_external_input": source_origin.source is EvidenceSource.USER_INPUT,
        "new_input_has_only_its_own_source_origin": (
            input_event.payload["evidence_origin_event_ids"] == [source_origin_id]
            and system.ledger.evidence_origin_ids(new_input.knowledge_event_id)
            == (f"{system.ledger.origin_namespace}:{source_origin_id}",)
        ),
        "recall_event_precedes_new_input": recall_event.sequence < input_event.sequence,
        "recall_not_a_parent_of_new_input": recall_event.event_id not in input_event.parent_event_ids,
        "recall_not_a_parent_of_new_candidate": recall_event.event_id not in candidate_event.parent_event_ids,
        "new_claim_is_not_merged_with_rehearsed_claim": (
            candidate_event.payload["fact"]["object"] == "书房"
            and candidate_event.payload["origin_input_event_id"] == new_input.origin_input_event_id
        ),
        "integrity": system.validate_integrity(),
        "event_count": len(system.ledger.events),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
