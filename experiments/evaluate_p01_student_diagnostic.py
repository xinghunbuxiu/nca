"""Measure material extraction separately from an actual learner response attempt."""
from __future__ import annotations

import json
from pathlib import Path

from nca.cognitive_cycle import CognitiveCycle
from nca.teaching_materials import load_student_course_material

ROOT = Path(__file__).resolve().parents[1]
COURSE = "ZH-PY-P01-AOE"


def run(handout_path: str | Path | None = None,
        assignment_path: str | Path | None = None) -> dict:
    handout = Path(handout_path) if handout_path else (
        ROOT / "docs/teaching/curriculum/zh/pinyin/P01_A_O_E/STUDENT_HANDOUT.zh-CN.md"
    )
    assignment = Path(assignment_path) if assignment_path else (
        ROOT / "docs/teaching/curriculum/zh/pinyin/P01_A_O_E/ASSIGNMENT.zh-CN.md"
    )
    material = load_student_course_material(COURSE, handout, assignment)
    cycle = CognitiveCycle()

    # The handout is learning input. The assignment is a prompt for a learner
    # response, not another knowledge source; never ingest its questions as facts.
    handout_result = cycle.observe(material.handout.content, material.handout.source_id)

    # This is deliberately an exact, within-source retrieval probe. It is not
    # independent recall because the queried propositions occur in the handout.
    questions = {
        symbol: cycle.ask(f"{symbol}属于普通话的单韵母吗？")
        for symbol in ("a", "o", "e")
    }
    recall_statuses = {"DIRECT", "DERIVED"}
    return {
        "experiment": "P01 material extraction and within-source retrieval baseline",
        "course_id": material.course_id,
        "input_boundary": {
            "student_handout_loaded": True,
            "student_assignment_loaded_as_prompt": True,
            "student_assignment_ingested_as_knowledge": False,
            "teacher_guide_loaded": False,
            "answer_key_loaded": False,
            "target_facts_injected": False,
        },
        "observations": {
            "handout": handout_result,
        },
        "assignment": {
            "source_id": material.assignment.source_id,
            "content_sha256": material.assignment.content_sha256,
            "prompt_loaded": True,
            "prompt_ingested_as_knowledge": False,
            "learner_response_status": "NOT_ATTEMPTED",
            "learner_responses": [],
        },
        "aggregate": {
            "handout_parsed_count": len(handout_result["parsed"]),
            "handout_new_fact_count": sum(1 for item in handout_result["parsed"] if item["new"]),
            "handout_not_learned_count": len(handout_result["not_learned"]),
            "memory_fact_count": len(cycle.memory.facts),
        },
        "questions": questions,
        "interpretation": {
            "supported_question_grammar_used": True,
            "within_source_retrieval_observed": any(
                result.get("status") in recall_statuses for result in questions.values()
            ),
            "independent_recall_assessed": False,
            "assignment_performance_assessed": False,
            "symbol_recognition_assessed": False,
            "concept_understanding_established": False,
            "audio_capability_assessed": False,
            "note": (
                "DIRECT/DERIVED only indicates retrieval from facts parsed out of the same "
                "handout. It is not independent recall, an assignment answer, symbol recognition, "
                "or conceptual understanding."
            ),
        },
        "limitations": [
            "The current fact parser handles a narrow set of explicit Chinese sentence templates.",
            "The question grammar tests exact propositions and does not understand visual letter forms.",
            "The assignment is loaded as a learner prompt, but no learner response mechanism exists in this probe.",
            "No audio is supplied; pronunciation and listening remain unassessed.",
        ],
    }


def main() -> None:
    result = run()
    target = ROOT / "experiments/results/zh_pinyin_p01_student_diagnostic.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
