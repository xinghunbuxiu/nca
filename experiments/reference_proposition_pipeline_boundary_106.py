"""Prototype 106: audit the boundary between reference events and text facts.

This is an integration audit, not a new entity-resolution implementation.
"""
from __future__ import annotations

import json

from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.episode_memory import EpisodeEventType, EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure


def run_experiment() -> dict:
    ledger = EpisodeLedger(origin_namespace="prototype-106")
    interaction = CognitiveInteractionSession(ledger=ledger)
    interaction.record_perception(
        PerceptualObservation("cup-observation", 1, ("round", "handle"), (1.0, 2.0)),
        ConceptAssignment("cup-observation", "CREATED", "temporary-cup-concept", ()),
    )
    for index, context in enumerate(("kitchen", "table", "market"), start=1):
        interaction.receive_symbol(GroundingExposure(
            f"cup-exposure-{index}", "cup-signal",
            ("temporary-cup-concept",), context,
        ))
    resolution, reference_event = interaction.interpret_reference(ReferenceAttempt(
        "cup-reference", "cup-signal",
        ("temporary-cup-concept",), "current-scene",
    ))

    system = LearningUnderstandingSystem(ledger, individual_id="individual-1")
    receipt = system.learning.learn(
        "杯子位于厨房", source_id="prototype-106-input"
    )
    input_event = ledger.get(receipt.input_event_id)
    parse_event = ledger.get(receipt.parse_event_id)
    knowledge_event = ledger.get(receipt.knowledge_event_id)

    return {
        "reference_status": resolution.status,
        "reference_concept_id": resolution.concept_id,
        "reference_event_id": reference_event.event_id,
        "input_event_id": input_event.event_id,
        "input_parent_event_ids": list(input_event.parent_event_ids),
        "input_contains_reference_parent": reference_event.event_id in input_event.parent_event_ids,
        "parse_parent_event_ids": list(parse_event.parent_event_ids),
        "parsed_fact": parse_event.payload.get("parsed_fact"),
        "knowledge_fact": knowledge_event.payload.get("fact"),
        "knowledge_parent_event_ids": list(knowledge_event.parent_event_ids),
        "event_type_counts": {
            event_type.value: sum(event.event_type is event_type for event in ledger.events)
            for event_type in EpisodeEventType
            if any(event.event_type is event_type for event in ledger.events)
        },
        "conclusion": (
            "reference resolution and text fact learning coexist in one ledger, "
            "but the text-learning path does not consume or attach the reference result"
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
