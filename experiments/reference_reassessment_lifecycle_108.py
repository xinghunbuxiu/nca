"""Prototype 108: audit append-only reference reassessment and temporal boundaries."""
from __future__ import annotations

import json

from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure


def run_experiment() -> dict:
    session = CognitiveInteractionSession()
    session.record_perception(
        PerceptualObservation("cup-seen", 1, ("round", "handle"), (0.0, 0.0)),
        ConceptAssignment("cup-seen", "CREATED", "temporary-cup", ()),
    )
    initial, original = session.interpret_reference(ReferenceAttempt(
        "reference-108", "cup-signal", ("temporary-cup",), "scene-at-initial-time"
    ))
    later_exposures = []
    for index, context in enumerate(("kitchen", "table", "market"), start=1):
        _, event = session.receive_symbol(GroundingExposure(
            f"later-cup-{index}", "cup-signal", ("temporary-cup",), context
        ))
        later_exposures.append(event.event_id)
    revised, reassessment = session.reassess_reference("reference-108")
    restored = type(session.ledger).from_json(session.ledger.to_json())
    return {
        "initial_status": initial.status,
        "reassessed_status": revised.status,
        "original_event_id": original.event_id,
        "original_status_after_reassessment": session.ledger.get(original.event_id).payload["status"],
        "original_parent_event_ids": list(original.parent_event_ids),
        "later_learning_event_ids": later_exposures,
        "reassessment_parent_event_ids": list(reassessment.parent_event_ids),
        "event_sequence": {
            "original": original.sequence,
            "last_later_exposure": session.ledger.get(later_exposures[-1]).sequence,
            "reassessment": reassessment.sequence,
        },
        "reassessment_payload_has_cognitive_time": "cognitive_time" in reassessment.payload,
        "round_trip_preserved": restored.to_json() == session.ledger.to_json(),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
