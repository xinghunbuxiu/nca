"""Prototype 104: temporal succession versus proposition conflict.

This is an audit experiment over the current LearningUnderstandingSystem.
It deliberately does not add temporal semantics or modify production code.
"""
from __future__ import annotations

from typing import Any

from nca.episode_memory import EpisodeEventType
from nca.facts import Fact
from nca.learning_understanding import LearningUnderstandingSystem


def run_experiment() -> dict[str, Any]:
    system = LearningUnderstandingSystem(individual_id="prototype-104-individual")

    first = system.learning.learn("杯子位于厨房。", source_id="cup-location-first")
    first_tick = system.cognitive_time.current_tick
    system.cognitive_time.advance(steps=5)
    second = system.learning.learn("杯子位于办公室。", source_id="cup-location-second")
    second_tick = system.cognitive_time.current_tick

    first_input = system.ledger.get(first.input_event_id)
    second_input = system.ledger.get(second.input_event_id)
    first_candidate = system.ledger.get(first.knowledge_event_id)
    second_candidate = system.ledger.get(second.knowledge_event_id)

    location_query = system.knowledge.query("杯子", "位于")
    first_fact = Fact(**first_candidate.payload["fact"])
    second_fact = Fact(**second_candidate.payload["fact"])

    return {
        "experiment": "NCA prototype 104 temporal succession versus proposition conflict",
        "ticks": [first_tick, second_tick],
        "input_sequences": [first_input.sequence, second_input.sequence],
        "input_payloads_have_explicit_valid_time": all(
            any(key in event.payload for key in (
                "observed_at", "valid_time", "valid_from", "valid_to",
                "cognitive_tick", "event_tick",
            ))
            for event in (first_input, second_input)
        ),
        "candidate_facts": [
            (first_fact.subject, first_fact.relation, first_fact.object, first_fact.polarity),
            (second_fact.subject, second_fact.relation, second_fact.object, second_fact.polarity),
        ],
        "both_candidates_retained": (
            first.knowledge_event_id != second.knowledge_event_id
            and first_fact in system.knowledge.facts
            and second_fact in system.knowledge.facts
        ),
        "legacy_functional_relation_query_status": location_query["status"],
        "first_claim_assessment": system.learning.evidence_assessment_for(first_fact).status.value,
        "second_claim_assessment": system.learning.evidence_assessment_for(second_fact).status.value,
        "integrity": system.validate_integrity(),
        "event_types": [event.event_type.value for event in system.ledger.events],
        "input_event_ids": [first.input_event_id, second.input_event_id],
        "candidate_event_ids": [first.knowledge_event_id, second.knowledge_event_id],
        "time_advance_event_ids": [
            event.event_id for event in system.ledger.events
            if event.event_type is EpisodeEventType.COGNITIVE_TIME_ADVANCED
        ],
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
