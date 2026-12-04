"""Traceable article observation and surface-pattern discovery.

Sentence boundaries are punctuation/line-break heuristics. Repeated substrings
are structural candidates only; this module does not tokenize words, infer
semantics, assign truth, or use external language models.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable

from nca.cognition import Observation
from nca.candidate_discovery import CandidateDiscoveryConfig, discover_candidates


_BOUNDARIES = frozenset("。！？!?；;.\n\r")


@dataclass(frozen=True)
class SentenceUnit:
    sentence_id: str
    article_id: str
    source_id: str
    start: int
    end: int
    content: str
    content_sha256: str

    def validate(self, article: Observation) -> None:
        if self.article_id != article.observation_id:
            raise ValueError("sentence references a different article")
        if type(self.start) is not int or type(self.end) is not int:
            raise ValueError("sentence offsets must be integers")
        if self.start < 0 or self.end <= self.start or self.end > len(article.content):
            raise ValueError("sentence span is outside article")
        if article.content[self.start:self.end] != self.content:
            raise ValueError("sentence content does not match article span")
        expected = hashlib.sha256(self.content.encode("utf-8")).hexdigest()
        if self.content_sha256 != expected:
            raise ValueError("sentence content hash mismatch")


@dataclass(frozen=True)
class ArticlePatternOccurrence:
    article_id: str
    source_id: str
    sentence_id: str
    article_start: int
    article_end: int
    sentence_start: int
    sentence_end: int
    left_context: str
    right_context: str
    sentence_sha256: str


@dataclass(frozen=True)
class ArticlePatternCandidate:
    candidate_id: str
    value: str
    occurrences: tuple[ArticlePatternOccurrence, ...]
    occurrence_count: int
    distinct_sentences: int
    distinct_articles: int
    distinct_left_contexts: int
    distinct_right_contexts: int
    evidence_kind: str = "REPEATED_SURFACE_PATTERN"
    status: str = "CANDIDATE"


@dataclass(frozen=True)
class ArticleLearningResult:
    articles: tuple[Observation, ...]
    sentences: tuple[SentenceUnit, ...]
    candidates: tuple[ArticlePatternCandidate, ...]

    def to_dict(self) -> dict:
        return {
            "articles": [asdict(item) for item in self.articles],
            "sentences": [asdict(item) for item in self.sentences],
            "candidates": [{
                **asdict(item),
                "occurrences": [asdict(row) for row in item.occurrences],
            } for item in self.candidates],
        }


def split_article(article: Observation) -> tuple[SentenceUnit, ...]:
    """Split on a deliberately small punctuation set while preserving spans."""
    article.validate()
    content = article.content
    units: list[SentenceUnit] = []
    start = 0
    for index, char in enumerate(content):
        if char not in _BOUNDARIES:
            continue
        end = index + 1
        left = start
        right = end
        while left < right and content[left].isspace():
            left += 1
        while right > left and content[right - 1].isspace():
            right -= 1
        if left < right:
            value = content[left:right]
            identity = f"{article.observation_id}:{left}:{right}"
            sentence_id = "sent-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
            digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
            units.append(SentenceUnit(
                sentence_id, article.observation_id, article.source_id,
                left, right, value, digest,
            ))
        start = end
    left = start
    right = len(content)
    while left < right and content[left].isspace():
        left += 1
    while right > left and content[right - 1].isspace():
        right -= 1
    if left < right:
        value = content[left:right]
        identity = f"{article.observation_id}:{left}:{right}"
        sentence_id = "sent-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
        units.append(SentenceUnit(
            sentence_id, article.observation_id, article.source_id,
            left, right, value, digest,
        ))
    for unit in units:
        unit.validate(article)
    return tuple(units)


class ArticleLearningSession:
    """Append-only raw articles with deterministic structural candidate views."""

    def __init__(self, config: CandidateDiscoveryConfig = CandidateDiscoveryConfig()):
        config.validate()
        self.config = config
        self._articles: dict[str, Observation] = {}

    @property
    def articles(self) -> tuple[Observation, ...]:
        return tuple(self._articles.values())

    def add_article(self, article: Observation) -> bool:
        article.validate()
        existing = self._articles.get(article.observation_id)
        if existing is not None:
            if existing != article:
                raise ValueError("article_id already exists with different content")
            return False
        self._articles[article.observation_id] = article
        return True

    def analyze(self) -> ArticleLearningResult:
        sentences: list[SentenceUnit] = []
        sentence_observations: list[Observation] = []
        sentence_to_article: dict[str, SentenceUnit] = {}
        for article in self.articles:
            for unit in split_article(article):
                sentences.append(unit)
                sentence_to_article[unit.sentence_id] = unit
                sentence_observations.append(Observation.create(
                    unit.sentence_id, unit.content, unit.source_id
                ))

        discovered = discover_candidates(sentence_observations, self.config)
        candidates: list[ArticlePatternCandidate] = []
        for candidate in discovered:
            occurrences: list[ArticlePatternOccurrence] = []
            for row in candidate.occurrences:
                unit = sentence_to_article[row.observation_id]
                occurrences.append(ArticlePatternOccurrence(
                    article_id=unit.article_id,
                    source_id=unit.source_id,
                    sentence_id=unit.sentence_id,
                    article_start=unit.start + row.start,
                    article_end=unit.start + row.end,
                    sentence_start=row.start,
                    sentence_end=row.end,
                    left_context=row.left_context,
                    right_context=row.right_context,
                    sentence_sha256=unit.content_sha256,
                ))
            candidates.append(ArticlePatternCandidate(
                candidate_id=candidate.candidate_id,
                value=candidate.value,
                occurrences=tuple(occurrences),
                occurrence_count=candidate.occurrence_count,
                distinct_sentences=len({row.sentence_id for row in occurrences}),
                distinct_articles=len({row.article_id for row in occurrences}),
                distinct_left_contexts=candidate.distinct_left_contexts,
                distinct_right_contexts=candidate.distinct_right_contexts,
            ))
        return ArticleLearningResult(
            articles=self.articles,
            sentences=tuple(sentences),
            candidates=tuple(candidates),
        )

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "config": asdict(self.config),
            "articles": [asdict(item) for item in self.articles],
        }

    @classmethod
    def restore(cls, payload: dict) -> "ArticleLearningSession":
        if not isinstance(payload, dict) or set(payload) != {
            "schema_version", "config", "articles"
        }:
            raise ValueError("invalid article learning checkpoint fields")
        if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
            raise ValueError("unsupported article learning checkpoint schema")
        if not isinstance(payload["articles"], list):
            raise ValueError("checkpoint articles must be a list")
        config = CandidateDiscoveryConfig(**payload["config"])
        session = cls(config)
        for row in payload["articles"]:
            if not isinstance(row, dict) or set(row) != {
                "observation_id", "content", "source_id", "modality", "content_sha256"
            }:
                raise ValueError("invalid raw article record")
            session.add_article(Observation(**row))
        if session.snapshot() != payload:
            raise ValueError("article checkpoint failed deterministic replay")
        return session
