"""Context variation analysis for traceable article surface candidates.

This module compares exact local character contexts only. It does not infer
word senses, semantic roles, syntax, truth, or whether two contexts express
different meanings.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json

from nca.article_learning import ArticleLearningResult, ArticlePatternCandidate, ArticlePatternOccurrence


@dataclass(frozen=True)
class ContextGroup:
    context_id: str
    candidate_id: str
    value: str
    left_context: str
    right_context: str
    occurrences: tuple[ArticlePatternOccurrence, ...]
    occurrence_count: int
    distinct_articles: int


@dataclass(frozen=True)
class ContextVariation:
    candidate_id: str
    value: str
    groups: tuple[ContextGroup, ...]
    context_group_count: int
    occurrence_count: int
    distinct_articles: int
    status: str = "CONTEXT_VARIATION_ONLY"
    interpretation: str = "UNDETERMINED"


@dataclass(frozen=True)
class ContextDelta:
    candidate_id: str
    value: str
    added_context_ids: tuple[str, ...]
    removed_context_ids: tuple[str, ...]
    before_occurrences: int
    after_occurrences: int
    status: str = "OBSERVATION_DELTA_ONLY"


def _context_id(candidate_id: str, left: str, right: str) -> str:
    payload = json.dumps(
        {"candidate_id": candidate_id, "left": left, "right": right},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return "ctx-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


def analyze_candidate_context(candidate: ArticlePatternCandidate) -> ContextVariation:
    """Group occurrences by exact left/right character context."""
    grouped: dict[tuple[str, str], list[ArticlePatternOccurrence]] = {}
    for occurrence in candidate.occurrences:
        grouped.setdefault(
            (occurrence.left_context, occurrence.right_context), []
        ).append(occurrence)

    groups: list[ContextGroup] = []
    for (left, right), occurrences in sorted(grouped.items()):
        ordered = tuple(sorted(
            occurrences,
            key=lambda item: (
                item.article_id, item.article_start, item.article_end,
                item.sentence_id,
            ),
        ))
        groups.append(ContextGroup(
            context_id=_context_id(candidate.candidate_id, left, right),
            candidate_id=candidate.candidate_id,
            value=candidate.value,
            left_context=left,
            right_context=right,
            occurrences=ordered,
            occurrence_count=len(ordered),
            distinct_articles=len({item.article_id for item in ordered}),
        ))

    return ContextVariation(
        candidate_id=candidate.candidate_id,
        value=candidate.value,
        groups=tuple(groups),
        context_group_count=len(groups),
        occurrence_count=len(candidate.occurrences),
        distinct_articles=len({
            item.article_id for item in candidate.occurrences
        }),
    )


def analyze_article_contexts(
    result: ArticleLearningResult,
) -> tuple[ContextVariation, ...]:
    """Return deterministic context groupings for every discovered candidate."""
    return tuple(
        analyze_candidate_context(candidate)
        for candidate in result.candidates
    )


def compare_context_variation(
    before: ContextVariation,
    after: ContextVariation,
) -> ContextDelta:
    """Compare two analyses of the same candidate without deleting history."""
    if before.candidate_id != after.candidate_id or before.value != after.value:
        raise ValueError("context comparisons require the same candidate identity")
    before_ids = {group.context_id for group in before.groups}
    after_ids = {group.context_id for group in after.groups}
    return ContextDelta(
        candidate_id=before.candidate_id,
        value=before.value,
        added_context_ids=tuple(sorted(after_ids - before_ids)),
        removed_context_ids=tuple(sorted(before_ids - after_ids)),
        before_occurrences=before.occurrence_count,
        after_occurrences=after.occurrence_count,
    )


def context_variation_to_dict(item: ContextVariation) -> dict:
    return asdict(item)
