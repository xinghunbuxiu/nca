"""Prototype 111: compare understanding queries against historical and current knowledge."""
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
    system = LearningUnderstandingSystem(individual_id="prototype-111")
    system.learning.learn("猫属于动物。", source_id="book-A")
    system.learning.learn("猫属于动物。", source_id="book-B")
    system.cognitive_time.advance(4)
    prefix_count = len(system.ledger.events)
    system.learning.learn("猫不属于动物。", source_id="book-C")
    historical = replay_prefix(system, prefix_count)
    past = historical.understanding.answer_question("猫属于动物吗？")
    current = system.understanding.answer_question("猫属于动物吗？")
    return {
        "historical_query_status": past["status"],
        "historical_evidence_status": past["evidence_assessment"]["status"],
        "historical_retrieved_candidates": past["retrieved_knowledge_event_ids"],
        "current_query_status": current["status"],
        "current_evidence_status": current["evidence_assessment"]["status"],
        "current_retrieved_candidates": current["retrieved_knowledge_event_ids"],
        "historical_ledger_event_count_after_query": len(historical.ledger.events),
        "original_ledger_event_count": len(system.ledger.events),
        "historical_integrity_valid": historical.validate_integrity()["valid"],
        "current_integrity_valid": system.validate_integrity()["valid"],
    }

if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
