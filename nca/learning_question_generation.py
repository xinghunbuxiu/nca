"""Generate bounded learning questions from explicitly structured gaps.

This is a controlled question-construction component, not a semantic planner.
It does not interpret free-form criteria, search the web, or claim that a
generated question is useful until it is independently evaluated.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

INTENTS = frozenset({
    "DEFINE", "EXPLAIN_MECHANISM", "EXPLAIN_CAUSALITY",
    "COMPARE", "FIND_COUNTEREXAMPLE", "QUANTIFY",
})
LANGUAGES = frozenset({"en", "zh"})


@dataclass(frozen=True)
class LearningTarget:
    criterion_id: str
    target: str
    intent: str
    expected_answer_type: str
    verification_method: str
    priority: int = 1
    language: str = "en"

    def validate(self) -> None:
        for field in ("criterion_id", "target", "expected_answer_type", "verification_method"):
            _required(getattr(self, field), field)
        if self.intent not in INTENTS:
            raise ValueError("unsupported learning-question intent")
        if self.language not in LANGUAGES:
            raise ValueError("unsupported question language")
        if type(self.priority) is not int or self.priority < 1:
            raise ValueError("priority must be a positive integer")


@dataclass(frozen=True)
class GeneratedLearningQuestion:
    question_id: str
    criterion_id: str
    question_text: str
    intent: str
    expected_answer_type: str
    verification_method: str
    priority: int
    rationale: str


@dataclass(frozen=True)
class LearningQuestionPlan:
    task_id: str
    questions: tuple[GeneratedLearningQuestion, ...]
    uncovered_gap_ids: tuple[str, ...]


_EN = {
    "DEFINE": "What does {target} mean, and what are its defining properties?",
    "EXPLAIN_MECHANISM": "How does {target} work? Explain the steps and relationships involved.",
    "EXPLAIN_CAUSALITY": "What causes {target}, through which mechanisms, and under what conditions?",
    "COMPARE": "How does {target} differ from relevant alternatives, and what determines the difference?",
    "FIND_COUNTEREXAMPLE": "What is a valid counterexample to a claim about {target}, and why does it challenge that claim?",
    "QUANTIFY": "What measurable quantities describe {target}, what are their units, and what data supports them?",
}
_ZH = {
    "DEFINE": "{target}是什么意思？它有哪些关键属性？",
    "EXPLAIN_MECHANISM": "{target}是如何运作的？请说明涉及的步骤和关系。",
    "EXPLAIN_CAUSALITY": "{target}由什么引起？涉及哪些机制，又受什么条件影响？",
    "COMPARE": "{target}与相关对象有什么区别？决定这些差异的因素是什么？",
    "FIND_COUNTEREXAMPLE": "关于{target}的说法，存在哪些有效反例？为什么这些反例构成挑战？",
    "QUANTIFY": "用哪些可测量的量描述{target}？它们的单位是什么，数据依据是什么？",
}


def generate_learning_questions(*, diagnosis, targets: Iterable[LearningTarget]) -> LearningQuestionPlan:
    """Construct one traceable question per structured, currently open gap."""
    if not isinstance(diagnosis.task_id, str) or not diagnosis.task_id.strip():
        raise ValueError("diagnosis must include a task_id")
    gap_ids = set(diagnosis.gap_criterion_ids)
    target_rows = tuple(targets)
    seen = set()
    questions = []
    covered = set()

    for target in target_rows:
        target.validate()
        if target.criterion_id in seen:
            raise ValueError("only one target per criterion is accepted in this version")
        seen.add(target.criterion_id)
        if target.criterion_id not in gap_ids:
            raise ValueError("learning target does not reference an open diagnosed gap")
        template = (_EN if target.language == "en" else _ZH)[target.intent]
        question_text = template.format(target=target.target.strip())
        question_id = f"{diagnosis.task_id}:{target.criterion_id}:{target.intent.lower()}"
        questions.append(GeneratedLearningQuestion(
            question_id=question_id,
            criterion_id=target.criterion_id,
            question_text=question_text,
            intent=target.intent,
            expected_answer_type=target.expected_answer_type,
            verification_method=target.verification_method,
            priority=target.priority,
            rationale=(
                f"Targets diagnosed gap {target.criterion_id}; "
                f"answer must be checked by {target.verification_method}."
            ),
        ))
        covered.add(target.criterion_id)

    questions.sort(key=lambda item: (-item.priority, item.criterion_id))
    return LearningQuestionPlan(
        task_id=diagnosis.task_id,
        questions=tuple(questions),
        uncovered_gap_ids=tuple(sorted(gap_ids - covered)),
    )


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
