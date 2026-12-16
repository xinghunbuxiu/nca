"""Prototype 109: reconstruct evidence availability from immutable ledger prefixes."""
from __future__ import annotations

import json

from nca.episode_memory import EpisodeLedger, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem


def replay_prefix(system: LearningUnderstandingSystem, event_count: int):
    prefix = EpisodeLedger(origin_namespace=system.ledger.origin_namespace)
    for event in system.ledger.events[:event_count]:
        prefix.append(
            event_id=event.event_id,
            event_type=event.event_type,
            source=event.source,
            payload=event.payload,
            parent_event_ids=event.parent_event_ids,
        )
    return LearningUnderstandingSystem(prefix, individual_id=system.individual_id)


def run_experiment() -> dict:
    system = LearningUnderstandingSystem(individual_id="prototype-109")
    system.learning.learn("猫属于动物。", source_id="book-A")
    system.learning.learn("猫属于动物。", source_id="book-B")
    system.cognitive_time.advance(4)
    active_count = len(system.ledger.events)

    withdrawal = system.learning.withdraw_source("book-A", source=EvidenceSource.USER_INPUT)
    system.cognitive_time.advance(2)
    withdrawn_count = len(system.ledger.events)

    restoration = system.learning.restore_source("book-A", source=EvidenceSource.USER_INPUT)
    system.cognitive_time.advance(1)
    restored_count = len(system.ledger.events)

    snapshots = {
        "active": replay_prefix(system, active_count),
        "withdrawn": replay_prefix(system, withdrawn_count),
        "restored": replay_prefix(system, restored_count),
    }
    fact = system.knowledge.facts[0]
    return {
        "snapshots": {
            name: {
                "event_count": len(snapshot.ledger.events),
                "cognitive_tick": snapshot.cognitive_time.current_tick,
                "source_status": next(iter(snapshot.learning._source_status_by_origin.values())),
                "evidence_status": snapshot.learning.evidence_assessment_for(
                    snapshot.knowledge.facts[0]
                ).status.value,
            }
            for name, snapshot in snapshots.items()
        },
        "withdrawal_event_id": withdrawal["source_status_event_id"],
        "restoration_event_id": restoration["source_status_event_id"],
        "final_ledger_event_count": len(system.ledger.events),
        "final_evidence_status": system.learning.evidence_assessment_for(fact).status.value,
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
