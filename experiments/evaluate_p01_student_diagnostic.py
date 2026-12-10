"""Probe the existing cognition parser against learner-visible P01 material only.

This is a capability diagnostic, not a teaching success benchmark. It deliberately
does not load the teacher guide or answer key and does not inject target facts.
"""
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

    questions = {
        symbol: cycle.ask(f"{symbol}是什么？")
        for symbol in ("a", "o", "e")
    }
    all_parsed = handout_result["parsed"] + assignment_result["parsed"]
    all_rejected = handout_result["not_learned"] + assignment_result["not_learned"]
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
            "can_demonstrate_p01_symbol_recognition": False,
            "can_demonstrate_p01_concept_understanding": False,
            "can_demonstrate_p01_recall": any(
                result.get("status") not in {"UNKNOWN"} for result in questions.values()
            ),
            "audio_capability_assessed": False,
            "note": "Any parsed fact is only a match to the existing explicit sentence templates; it is not proof of symbol or phonological understanding.",
        },
        "limitations": [
            "The current fact parser handles a narrow set of explicit Chinese sentence templates.",
            "This probe does not add a Pinyin parser or teach the expected answers.",
            "No audio is supplied; pronunciation and listening remain unassessed.",
        ],
    }


def main() -> None:
    result = run()
    target = ROOT / "experiments/results/zh_pinyin_p01_student_diagnostic.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\\n",
                      encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
