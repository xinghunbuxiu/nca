"""Probe existing cognition against learner-visible P01 material only."""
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
    handout_result = cycle.observe(material.handout.content, material.handout.source_id)
    assignment_result = cycle.observe(material.assignment.content, material.assignment.source_id)

    # Use the inference engine's supported proposition-question grammar.
    # The expected relation/object are not injected into memory.
    questions = {
        symbol: cycle.ask(f"{symbol}属于普通话的单韵母吗？")
        for symbol in ("a", "o", "e")
    }
    all_parsed = handout_result["parsed"] + assignment_result["parsed"]
    all_rejected = handout_result["not_learned"] + assignment_result["not_learned"]
    recall_statuses = {"DIRECT", "DERIVED"}
    return {
        "experiment": "P01 learner-side cognition diagnostic",
        "course_id": material.course_id,
        "input_boundary": {
            "student_handout_loaded": True,
            "student_assignment_loaded": True,
            "teacher_guide_loaded": False,
            "answer_key_loaded": False,
            "target_facts_injected": False,
        },
        "observations": {
            "handout": handout_result,
            "assignment": assignment_result,
        },
        "aggregate": {
            "parsed_count": len(all_parsed),
            "new_fact_count": sum(1 for item in all_parsed if item["new"]),
            "not_learned_count": len(all_rejected),
            "memory_fact_count": len(cycle.memory.facts),
        },
        "questions": questions,
        "interpretation": {
            "supported_question_grammar_used": True,
            "has_recall_evidence": any(
                result.get("status") in recall_statuses for result in questions.values()
            ),
            "symbol_recognition_assessed": False,
            "concept_understanding_established": False,
            "audio_capability_assessed": False,
            "note": (
                "DIRECT/DERIVED only indicates a proof in the narrow symbolic fact engine. "
                "It does not by itself establish symbol recognition or conceptual understanding."
            ),
        },
        "limitations": [
            "The current fact parser handles a narrow set of explicit Chinese sentence templates.",
            "The question grammar tests exact propositions and does not understand visual letter forms.",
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
