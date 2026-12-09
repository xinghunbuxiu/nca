"""Demonstrate structured gap-to-question construction without semantic claims."""
from types import SimpleNamespace

from nca.learning_question_generation import LearningTarget, generate_learning_questions


def main() -> None:
    diagnosis = SimpleNamespace(
        task_id="controlled-noaa-learning-task",
        gap_criterion_ids=("freshwater-availability", "warming-precipitation"),
    )
    plan = generate_learning_questions(
        diagnosis=diagnosis,
        targets=(
            LearningTarget(
                "freshwater-availability", "regional freshwater availability",
                "EXPLAIN_MECHANISM", "mechanism and evidence",
                "verify with independent hydrological data", 2,
            ),
            LearningTarget(
                "warming-precipitation", "warming and precipitation extremes",
                "EXPLAIN_CAUSALITY", "causal explanation",
                "test against climate observations", 1,
            ),
        ),
    )
    for question in plan.questions:
        print(f"[{question.criterion_id}] {question.question_text}")
        print(f"  Expected: {question.expected_answer_type}")
        print(f"  Verify: {question.verification_method}")
    print("Uncovered gaps:", ", ".join(plan.uncovered_gap_ids) or "none")


if __name__ == "__main__":
    main()
