"""Conservative checking of question-linked context replication.

A matching exact context in a new independent source is a replication
observation. Missing contexts are NOT_OBSERVED, never automatically treated as
counterexamples. New contexts are recorded without semantic interpretation.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

from nca.article_learning import split_article
from nca.cognition import Observation
from nca.question_generation import ResearchQuestion


CONTEXT_CHECK_STATUSES = frozenset({
    "REPLICATED_IN_NEW_SOURCE",
    "SAME_SOURCE_ONLY",
    "NOT_OBSERVED",
})


@dataclass(frozen=True)
class ContextReplicationCheck:
    context_id: str
    left_context: str
    right_context: str
    status: str
    matched_observation_ids: tuple[str, ...]
    matched_source_ids: tuple[str, ...]

    def validate(self) -> None:
        if self.status not in CONTEXT_CHECK_STATUSES:
            raise ValueError("invalid context replication status")
        if not self.context_id:
            raise ValueError("context_id must be non-empty")
        if self.status == "REPLICATED_IN_NEW_SOURCE" and not self.matched_source_ids:
            raise ValueError("replication requires a matched new source")
        if self.status == "SAME_SOURCE_ONLY" and not self.matched_observation_ids:
            raise ValueError("same-source status requires a matched observation")
        if self.status == "NOT_OBSERVED" and (
            self.matched_observation_ids or self.matched_source_ids
        ):
            raise ValueError("not-observed status cannot contain matches")


@dataclass(frozen=True)
class QuestionMaterialCheck:
    question_id: str
    checked_observation_ids: tuple[str, ...]
    independent_source_ids: tuple[str, ...]
    context_checks: tuple[ContextReplicationCheck, ...]
    new_context_signatures: tuple[tuple[str, str], ...]
    interpretation: str = "OBSERVATION_ONLY"
    absence_means_false: bool = False


def check_question_against_new_material(
    question: ResearchQuestion,
    observations: Iterable[Observation],
    context_window: int = 2,
) -> QuestionMaterialCheck:
    """Check exact context signatures in supplied new articles.

    A context counts as independently replicated only if it appears in an
    observation whose source_id was not among the question's original sources.
    No absence-based falsification is performed.
    """
    question.validate()
    if type(context_window) is not int or context_window < 0:
        raise ValueError("context_window must be a non-negative integer")

    items = tuple(observations)
    seen_ids: set[str] = set()
    for item in items:
        item.validate()
        if item.observation_id in seen_ids:
            raise ValueError("duplicate observation_id in new material")
        seen_ids.add(item.observation_id)

    original_sources = set(question.source_ids)
    signatures = dict(zip(question.context_ids, question.context_signatures))
    matches: dict[str, list[tuple[str, str]]] = {
        context_id: [] for context_id in question.context_ids
    }
    novel: set[tuple[str, str]] = set()

    for article in items:
        for sentence in split_article(article):
            content = sentence.content
            start = 0
            while True:
                position = content.find(question.candidate_value, start)
                if position < 0:
                    break
                end = position + len(question.candidate_value)
                signature = (
                    content[max(0, position - context_window):position],
                    content[end:min(len(content), end + context_window)],
                )
                context_id = next(
                    (key for key, value in signatures.items() if value == signature),
                    None,
                )
                if context_id is None:
                    novel.add(signature)
                else:
                    matches[context_id].append((
                        article.observation_id, article.source_id
                    ))
                start = position + 1

    checks: list[ContextReplicationCheck] = []
    for context_id in question.context_ids:
        rows = matches[context_id]
        new_sources = tuple(sorted({
            source_id for _, source_id in rows
            if source_id not in original_sources
        }))
        observation_ids = tuple(sorted({observation_id for observation_id, _ in rows}))
        if new_sources:
            status = "REPLICATED_IN_NEW_SOURCE"
        elif rows:
            status = "SAME_SOURCE_ONLY"
        else:
            status = "NOT_OBSERVED"
        check = ContextReplicationCheck(
            context_id=context_id,
            left_context=signatures[context_id][0],
            right_context=signatures[context_id][1],
            status=status,
            matched_observation_ids=observation_ids,
            matched_source_ids=tuple(sorted({source for _, source in rows})),
        )
        check.validate()
        checks.append(check)

    return QuestionMaterialCheck(
        question_id=question.question_id,
        checked_observation_ids=tuple(sorted(seen_ids)),
        independent_source_ids=tuple(sorted({
            item.source_id for item in items
            if item.source_id not in original_sources
        })),
        context_checks=tuple(checks),
        new_context_signatures=tuple(sorted(novel)),
    )


def question_material_check_to_dict(item: QuestionMaterialCheck) -> dict:
    return asdict(item)
