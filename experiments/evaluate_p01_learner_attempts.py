"""Run a no-model prompt-understanding baseline on the real P01 assignment."""
from __future__ import annotations

import json
from pathlib import Path
import re

from nca.cognitive_cycle import CognitiveCycle
from nca.learner_attempt import LearnerAttempt
from nca.teaching import Exercise
from nca.teaching_materials import load_student_course_material

ROOT = Path(__file__).resolve().parents[1]
COURSE = "ZH-PY-P01-AOE"
_QUESTION = re.compile(r"(?ms)^\s*(\d+)\.\s+(.*?)(?=^\s*\d+\.\s+|\Z)")


def extract_exercises(assignment_text: str) -> tuple[Exercise, ...]:
    """Extract numbered exercise boundaries only; do not infer their meaning."""
    matches = list(_QUESTION.finditer(assignment_text))
    exercises = tuple(
        Exercise(f"P01-Q{int(match.group(1)):02d}", match.group(2).strip())
        for match in matches
    )
    if not exercises:
        raise ValueError("assignment contains no numbered exercises")
    ids = [int(match.group(1)) for match in matches]
    if ids != list(range(1, len(ids) + 1)):
        raise ValueError("assignment exercise numbering must be contiguous from 1")
    return exercises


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
    learning_input = cycle.observe(material.handout.content, material.handout.source_id)
    exercises = extract_exercises(material.assignment.content)
    learner = LearnerAttempt(cycle)
    attempts = [learner.attempt(exercise) for exercise in exercises]

    serialized = [
        {
            "exercise_id": item.exercise_id,
            "prompt": item.prompt,
            "prompt_sha256": item.prompt_sha256,
            "prompt_status": item.prompt_status,
            "response_type": item.response_type,
            "content": item.content,
            "response_sha256": item.response_sha256,
            "evidence": list(item.evidence),
            "attempted_at": item.attempted_at,
        }
        for item in attempts
    ]
    return {
        "experiment": "P01 no-model learner prompt-understanding baseline",
        "course_id": material.course_id,
        "input_boundary": {
            "student_handout_loaded": True,
            "student_assignment_loaded_as_prompt": True,
            "assignment_ingested_as_knowledge": False,
            "teacher_guide_loaded": False,
            "answer_key_loaded": False,
            "target_facts_injected": False,
            "external_model_used": False,
            "external_search_used": False,
        },
        "learning_input": learning_input,
        "attempts": serialized,
        "aggregate": {
            "exercise_count": len(attempts),
            "supported_prompt_count": sum(
                item.prompt_status == "SUPPORTED" for item in attempts
            ),
            "unsupported_prompt_count": sum(
                item.prompt_status == "UNSUPPORTED_PROMPT" for item in attempts
            ),
            "answer_count": sum(item.response_type == "ANSWER" for item in attempts),
            "unsure_count": sum(item.response_type == "UNSURE" for item in attempts),
            "question_count": sum(item.response_type == "QUESTION" for item in attempts),
            "no_response_count": sum(item.response_type is None for item in attempts),
        },
        "interpretation": {
            "assignment_performance_assessed": False,
            "concept_understanding_established": False,
            "prompt_support_assessed": True,
            "note": (
                "This is a prompt-capability probe, not a graded assignment. "
                "UNSUPPORTED_PROMPT means the current question parser cannot interpret "
                "the exercise form; it does not mean the learner does not know the answer. "
                "UNSURE is reserved for a recognized question whose evidence is absent."
            ),
        },
        "limitations": [
            "The symbolic question grammar supports only exact proposition questions.",
            "No arbitrary natural-language question understanding is implemented.",
            "No visual symbol recognition, audio perception, or pronunciation is assessed.",
        ],
    }


def main() -> None:
    result = run()
    target = ROOT / "experiments/results/zh_pinyin_p01_learner_attempts.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
