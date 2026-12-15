"""Prototype 105: lexical category versus individual entity identity boundary.

Cross-audits perception tracking, symbol grounding, and proposition storage.
No production code or entity-identity schema is introduced.
"""
from __future__ import annotations

from typing import Any

from nca.concept_formation import ConceptLearner, PerceptualObservation
from nca.facts import FactMemory, parse_sentence
from nca.symbol_grounding import GroundingExposure, SymbolGroundingLearner


def run_experiment() -> dict[str, Any]:
    perception = ConceptLearner()
    assignments = perception.observe_frame(0, (
        PerceptualObservation("object-left", 0, ("round", "ceramic"), (0.0, 0.0)),
        PerceptualObservation("object-right", 0, ("round", "ceramic"), (2.0, 0.0)),
    ))
    concept_ids = tuple(item.concept_id for item in assignments)

    grounding = SymbolGroundingLearner()
    for index, context in enumerate(("left-home", "left-garden", "left-market")):
        first_grounding = grounding.observe(
            GroundingExposure(
                f"cup-word-left-{index}", "signal-cup", (concept_ids[0],), context
            )
        )
    for index, context in enumerate(("right-home", "right-garden", "right-market")):
        second_grounding = grounding.observe(
            GroundingExposure(
                f"cup-word-right-{index}", "signal-cup", (concept_ids[1],), context
            )
        )

    first_parse = parse_sentence("杯子位于厨房。", source="observation-left")
    second_parse = parse_sentence("杯子位于办公室。", source="observation-right")
    memory = FactMemory()
    memory.add(first_parse.fact)
    memory.add(second_parse.fact)

    return {
        "experiment": "NCA prototype 105 lexical category versus individual entity identity",
        "perception_assignments": [
            {"observation_id": item.observation_id, "status": item.status,
             "concept_id": item.concept_id}
            for item in assignments
        ],
        "distinct_perceptual_concepts": len(set(concept_ids)) == 2,
        "symbol_grounding_statuses": [first_grounding.status, second_grounding.status],
        "symbol_grounding_concept_id": second_grounding.concept_id,
        "symbol_support_concept_ids": sorted(item.concept_id for item in second_grounding.support),
        "parsed_subjects": [first_parse.fact.subject, second_parse.fact.subject],
        "parsed_facts_have_entity_reference": all(
            hasattr(item.fact, "entity_id") or hasattr(item.fact, "concept_id")
            for item in (first_parse, second_parse)
        ),
        "fact_memory_count": len(memory.facts),
        "same_surface_subject": first_parse.fact.subject == second_parse.fact.subject,
        "functional_query": memory.query("杯子", "位于")["status"],
        "fact_subjects": sorted({fact.subject for fact in memory.facts}),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
