"""Evidence-linked research questions from structural article observations.

Question generation here is deliberately narrow and deterministic. It asks
what should be checked next from observed context variation; it does not
generate semantic answers, meanings, facts, or validated hypotheses.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from nca.article_context import ContextVariation


@dataclass(frozen=True)
class ResearchQuestion:
    question_id: str
    candidate_id: str
    candidate_value: str
    question_kind: str
    prompt: str
    context_ids: tuple[str, ...]
    context_signatures: tuple[tuple[str, str], ...]
    article_ids: tuple[str, ...]
    source_ids: tuple[str, ...]
    answer_status: str = "UNANSWERED"
    answer: str = ""
    evidence_status: str = "OBSERVATION_ONLY"

    def validate(self) -> None:
        for name in (
            "question_id", "candidate_id", "candidate_value",
            "question_kind", "prompt", "answer_status", "evidence_status",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.answer_status != "UNANSWERED" or self.answer:
            raise ValueError("generated questions must remain unanswered")
        if self.evidence_status != "OBSERVATION_ONLY":
            raise ValueError("generated questions cannot claim validated evidence")
        if not self.context_ids or not self.context_signatures or not self.article_ids or not self.source_ids:
            raise ValueError("questions require traceable context, article and source references")
        if len(self.context_ids) != len(self.context_signatures):
            raise ValueError("context IDs and signatures must have matching lengths")
        if any(
            not isinstance(pair, tuple) or len(pair) != 2
            or not all(isinstance(value, str) for value in pair)
            for pair in self.context_signatures
        ):
            raise ValueError("context signatures must be pairs of strings")


def _question_id(candidate_id: str, kind: str, context_ids: tuple[str, ...]) -> str:
    payload = json.dumps(
        {"candidate_id": candidate_id, "kind": kind, "context_ids": context_ids},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return "q-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


def generate_research_questions(
    variations: Iterable[ContextVariation],
) -> tuple[ResearchQuestion, ...]:
    """Generate bounded questions only where at least two context groups exist."""
    questions: list[ResearchQuestion] = []
    for variation in variations:
        if variation.context_group_count < 2:
            continue
        ordered_groups = tuple(sorted(variation.groups, key=lambda group: group.context_id))
        context_ids = tuple(group.context_id for group in ordered_groups)
        context_signatures = tuple(
            (group.left_context, group.right_context) for group in ordered_groups
        )
        article_ids = tuple(sorted({
            occurrence.article_id
            for group in variation.groups
            for occurrence in group.occurrences
        }))
        source_ids = tuple(sorted({
            occurrence.source_id
            for group in variation.groups
            for occurrence in group.occurrences
        }))
        prompt = (
            f"候选片段“{variation.value}”在已观察材料中出现了 "
            f"{variation.context_group_count} 种精确局部上下文。"
            "这些上下文差异能否在新增、独立来源的材料中重复出现？"
            "目前不判断它们是否代表不同含义。"
        )
        item = ResearchQuestion(
            question_id=_question_id(
                variation.candidate_id, "CROSS_SOURCE_CONTEXT_REPLICATION",
                context_ids,
            ),
            candidate_id=variation.candidate_id,
            candidate_value=variation.value,
            question_kind="CROSS_SOURCE_CONTEXT_REPLICATION",
            prompt=prompt,
            context_ids=context_ids,
            context_signatures=context_signatures,
            article_ids=article_ids,
            source_ids=source_ids,
        )
        item.validate()
        questions.append(item)
    questions.sort(key=lambda item: (item.candidate_value, item.question_id))
    return tuple(questions)


class ResearchQuestionLedger:
    """Append-only question ledger with deterministic IDs and idempotent retries."""

    def __init__(self, questions: Iterable[ResearchQuestion] = ()) -> None:
        self._questions: dict[str, ResearchQuestion] = {}
        for question in questions:
            self.add(question)

    @property
    def questions(self) -> tuple[ResearchQuestion, ...]:
        return tuple(self._questions.values())

    def add(self, question: ResearchQuestion) -> bool:
        question.validate()
        existing = self._questions.get(question.question_id)
        if existing is not None:
            if existing != question:
                raise ValueError("question_id already exists with different content")
            return False
        self._questions[question.question_id] = question
        return True

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "questions": [{
                **asdict(item),
                "context_ids": list(item.context_ids),
                "context_signatures": [list(pair) for pair in item.context_signatures],
                "article_ids": list(item.article_ids),
                "source_ids": list(item.source_ids),
            } for item in self.questions],
        }

    @classmethod
    def restore(cls, payload: dict) -> "ResearchQuestionLedger":
        if not isinstance(payload, dict) or set(payload) != {
            "schema_version", "questions"
        }:
            raise ValueError("invalid research question snapshot fields")
        if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
            raise ValueError("unsupported research question snapshot schema")
        if not isinstance(payload["questions"], list):
            raise ValueError("questions must be a list")
        rows = []
        expected = {
            "question_id", "candidate_id", "candidate_value", "question_kind",
            "prompt", "context_ids", "context_signatures", "article_ids", "source_ids",
            "answer_status", "answer", "evidence_status",
        }
        for source_row in payload["questions"]:
            if not isinstance(source_row, dict) or set(source_row) != expected:
                raise ValueError("invalid research question record")
            row = dict(source_row)
            for key in ("context_ids", "article_ids", "source_ids"):
                if not isinstance(row[key], list):
                    raise ValueError(f"{key} must be a list")
                row[key] = tuple(row[key])
            if not isinstance(row["context_signatures"], list):
                raise ValueError("context_signatures must be a list")
            if any(not isinstance(pair, list) or len(pair) != 2 for pair in row["context_signatures"]):
                raise ValueError("each context signature must be a two-item list")
            row["context_signatures"] = tuple(tuple(pair) for pair in row["context_signatures"])
            rows.append(ResearchQuestion(**row))
        ledger = cls(rows)
        if ledger.snapshot() != payload:
            raise ValueError("research question snapshot failed deterministic replay")
        return ledger
