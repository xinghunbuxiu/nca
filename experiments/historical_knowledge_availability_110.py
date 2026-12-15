"""Prototype 110: replay knowledge views before and after later learning/conflict."""
from __future__ import annotations
import json
from nca.episode_memory import EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem

def replay_prefix(system, event_count):
    prefix = EpisodeLedger(origin_namespace=system.ledger.origin_namespace)
    for event in system.ledger.events[:event_count]:
        prefix.append(event_id=event.event_id, event_type=event.event_type,
                      source=event.source, payload=event.payload,
                      parent_event_ids=event.parent_event_ids)
    return LearningUnderstandingSystem(prefix, individual_id=system.individual_id)

def run_experiment() -> dict:
    system = LearningUnderstandingSystem(individual_id="prototype-110")
    system.learning.learn("猫属于动物。", source_id="book-A")
    supported = system.learning.learn("猫属于动物。", source_id="book-B")
    system.cognitive_time.advance(5)
    supported_prefix_count = len(system.ledger.events)
    later_fact = system.learning.learn("猫需要尾巴。", source_id="book-C")
    contradiction = system.learning.learn("猫不属于动物。", source_id="book-D")
    historical = replay_prefix(system, supported_prefix_count)
    return {
        "historical_tick": historical.cognitive_time.current_tick,
        "current_tick": system.cognitive_time.current_tick,
        "historical_fact_count": len(historical.knowledge.facts),
        "current_fact_count": len(system.knowledge.facts),
        "historical_revision_status": historical.learning.revision_for(historical.knowledge.facts[0])["state_status"],
        "current_revision_status": system.learning.revision_for(system.knowledge.facts[0])["state_status"],
        "historical_revision_event_id": historical.learning.revision_event_for(historical.knowledge.facts[0]),
        "supported_revision_event_id": supported.knowledge_revision_event_id,
        "later_fact_event_id": later_fact.knowledge_event_id,
        "later_conflict_revision_event_id": contradiction.knowledge_revision_event_id,
        "historical_integrity_valid": historical.validate_integrity()["valid"],
        "current_integrity_valid": system.validate_integrity()["valid"],
    }

if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
