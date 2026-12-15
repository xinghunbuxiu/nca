"""Prototype 112: audit lossless historical ledger-prefix reconstruction."""
from __future__ import annotations

import json

from nca.episode_memory import EpisodeLedger, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem


def replay_prefix(system: LearningUnderstandingSystem, event_count: int):
    """Replay a prefix through the ledger's canonical persisted schema."""
    document = json.loads(system.ledger.to_json())
    if not isinstance(event_count, int) or not 0 <= event_count <= len(document["events"]):
        raise ValueError("event_count must identify a valid ledger prefix")
    document["events"] = document["events"][:event_count]
    return EpisodeLedger.from_json(json.dumps(
        document, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ))


def event_fingerprint(event) -> dict:
    return {
        "event_id": event.event_id,
        "sequence": event.sequence,
        "event_type": event.event_type.value,
        "source": event.source.value,
        "parent_event_ids": list(event.parent_event_ids),
        "payload": event.payload,
    }


def run_experiment() -> dict:
    system = LearningUnderstandingSystem(individual_id="prototype-112")
    first = system.learning.learn("猫属于动物。", source_id="book-A")
    system.learning.learn("猫属于动物。", source_id="book-B")
    active_count = len(system.ledger.events)
    system.cognitive_time.advance(3)
    withdrawn = system.learning.withdraw_source("book-A", source=EvidenceSource.USER_INPUT)
    withdrawn_count = len(system.ledger.events)
    system.cognitive_time.advance(2)
    restored = system.learning.restore_source("book-A", source=EvidenceSource.USER_INPUT)
    restored_count = len(system.ledger.events)

    prefixes = {
        "active": active_count,
        "withdrawn": withdrawn_count,
        "restored": restored_count,
    }
    comparisons = {}
    for name, count in prefixes.items():
        replayed = replay_prefix(system, count)
        original_events = system.ledger.events[:count]
        comparisons[name] = {
            "event_metadata_equal": [
                event_fingerprint(event) for event in replayed.events
            ] == [event_fingerprint(event) for event in original_events],
            "origin_closures_equal": all(
                replayed.evidence_origin_ids(event.event_id)
                == system.ledger.evidence_origin_ids(event.event_id)
                for event in original_events
            ),
            "cognitive_tick": replayed.get(
                next(event.event_id for event in reversed(replayed.events)
                     if event.event_type.value == "COGNITIVE_TIME_ADVANCED")
            ).payload["current_tick"] if any(
                event.event_type.value == "COGNITIVE_TIME_ADVANCED"
                for event in replayed.events
            ) else 0,
            "integrity_valid": LearningUnderstandingSystem(
                replayed, individual_id=system.individual_id
            ).validate_integrity()["valid"],
        }

    full_round_trip = EpisodeLedger.from_json(system.ledger.to_json())
    return {
        "prefix_comparisons": comparisons,
        "full_round_trip_json_equal": full_round_trip.to_json() == system.ledger.to_json(),
        "origin_namespace_preserved": full_round_trip.origin_namespace == system.ledger.origin_namespace,
        "withdrawal_event_id": withdrawn["source_status_event_id"],
        "restoration_event_id": restored["source_status_event_id"],
        "first_input_event_id": first.input_event_id,
        "final_event_count": len(system.ledger.events),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
