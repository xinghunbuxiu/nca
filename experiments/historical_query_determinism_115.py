"""Prototype 115: audit semantic repeatability of historical understanding queries."""
from __future__ import annotations

import json

from nca.episode_memory import EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem


def semantic_signature(answer: dict) -> dict:
    """Keep meaning-bearing output while excluding generated query/retrieval event IDs."""
    return {
        "status": answer.get("status"),
        "answer": answer.get("answer"),
        "subject": answer.get("subject"),
        "relation": answer.get("relation"),
        "object": answer.get("object"),
        "polarity": answer.get("polarity"),
        "proofs": answer.get("proofs"),
        "epistemic_status": answer.get("epistemic_status"),
        "evidence_assessment": answer.get("evidence_assessment"),
        "retrieved_knowledge_event_ids": answer.get("retrieved_knowledge_event_ids"),
        "knowledge_event_ids": answer.get("knowledge_event_ids"),
        "premise_input_event_ids": answer.get("premise_input_event_ids"),
    }


def run_experiment() -> dict:
    source = LearningUnderstandingSystem(individual_id="prototype-115")
    source.learning.learn("猫属于动物。", source_id="book-A")
    source.learning.learn("猫属于动物。", source_id="book-B")
    prefix_json = source.to_json()

    first_system = LearningUnderstandingSystem.from_json(
        prefix_json, individual_id="prototype-115"
    )
    second_system = LearningUnderstandingSystem.from_json(
        prefix_json, individual_id="prototype-115"
    )
    question = "猫属于动物吗？"
    first = first_system.understanding.answer_question(question)
    repeated = first_system.understanding.answer_question(question)
    restored = second_system.understanding.answer_question(question)

    return {
        "first_equals_repeated_semantically": (
            semantic_signature(first) == semantic_signature(repeated)
        ),
        "first_equals_independent_restore_semantically": (
            semantic_signature(first) == semantic_signature(restored)
        ),
        "first_status": first["status"],
        "first_evidence_status": first["evidence_assessment"]["status"],
        "retrieved_knowledge_count": len(first["retrieved_knowledge_event_ids"]),
        "query_event_ids_are_distinct": len({
            first["query_event_id"], repeated["query_event_id"],
            restored["query_event_id"],
        }) == 3,
        "result_event_ids_are_distinct": len({
            first["result_event_id"], repeated["result_event_id"],
            restored["result_event_id"],
        }) == 3,
        "all_restored_ledgers_valid": all(
            system.validate_integrity()["valid"]
            for system in (first_system, second_system)
        ),
        "original_prefix_unchanged": source.to_json() == prefix_json,
        "event_counts": {
            "original": len(source.ledger.events),
            "first_restore_after_two_queries": len(first_system.ledger.events),
            "independent_restore_after_one_query": len(second_system.ledger.events),
        },
        "interpretation": (
            "Generated query/result/retrieval event IDs may differ, while the "
            "meaning-bearing answer and evidence projection should remain stable."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2, sort_keys=True))
