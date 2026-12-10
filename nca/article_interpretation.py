"""Model-agnostic semantic interpretation contract for article learning.

An injected interpreter may propose concepts, claims, and relations. Every
proposal must point to exact immutable source spans and remains a CANDIDATE.
This module validates provenance and shape; it does not understand language,
score truth, or promote proposals into established knowledge.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from typing import Protocol, runtime_checkable

from nca.cognition import Observation
from nca.claim_frame import ClaimFrame
from nca.article_relations import ClaimRelationCandidate, ClaimRelationGraph
from nca.article_argument_structure import ArgumentStructure


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _unique_ids(items, field: str) -> dict[str, object]:
    result = {}
    for item in items:
        identity = getattr(item, field)
        _required(identity, field)
        if identity in result:
            raise ValueError(f"duplicate {field}: {identity}")
        result[identity] = item
    return result


@dataclass(frozen=True)
class ArticleEvidenceSpan:
    span_id: str
    article_id: str
    start: int
    end: int
    text: str

    @classmethod
    def create(cls, article: Observation, start: int, end: int) -> "ArticleEvidenceSpan":
        article.validate()
        if type(start) is not int or type(end) is not int:
            raise ValueError("span offsets must be integers")
        if start < 0 or end <= start or end > len(article.content):
            raise ValueError("span is outside article")
        text = article.content[start:end]
        identity = f"{article.observation_id}:{start}:{end}"
        span_id = "span-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        return cls(span_id, article.observation_id, start, end, text)

    def validate(self, article: Observation) -> None:
        if self.article_id != article.observation_id:
            raise ValueError("evidence span references a different article")
        expected = self.create(article, self.start, self.end)
        if self != expected:
            raise ValueError("evidence span does not match immutable article content")


@dataclass(frozen=True)
class ConceptCandidate:
    concept_id: str
    label: str
    description: str
    evidence_span_ids: tuple[str, ...]
    status: str = "CANDIDATE"

    def validate(self) -> None:
        _required(self.concept_id, "concept_id")
        _required(self.label, "concept label")
        if not isinstance(self.description, str):
            raise ValueError("concept description must be a string")
        if not isinstance(self.evidence_span_ids, tuple) or not self.evidence_span_ids:
            raise ValueError("concept requires evidence span references")
        if any(not isinstance(x, str) or not x.strip() for x in self.evidence_span_ids):
            raise ValueError("concept evidence span IDs must be non-empty strings")
        if len(set(self.evidence_span_ids)) != len(self.evidence_span_ids):
            raise ValueError("concept evidence span IDs must be unique")
        if self.status != "CANDIDATE":
            raise ValueError("article interpretation cannot promote concepts")


@dataclass(frozen=True)
class ClaimCandidate:
    claim_id: str
    text: str
    claim_kind: str
    concept_ids: tuple[str, ...]
    evidence_span_ids: tuple[str, ...]
    status: str = "CANDIDATE"
    semantic_frame: ClaimFrame | None = None
    attribution: str = "UNRESOLVED"

    def validate(self, known_evidence_span_ids: set[str] | None = None) -> None:
        _required(self.claim_id, "claim_id")
        _required(self.text, "claim text")
        _required(self.claim_kind, "claim_kind")
        for name, values in (
            ("concept_ids", self.concept_ids),
            ("evidence_span_ids", self.evidence_span_ids),
        ):
            if not isinstance(values, tuple):
                raise ValueError(f"{name} must be a tuple")
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(set(values)) != len(values):
                raise ValueError(f"{name} must be unique")
        if not self.evidence_span_ids:
            raise ValueError("claim requires at least one evidence span")
        if self.status != "CANDIDATE":
            raise ValueError("article interpretation cannot promote claims")
        if self.attribution not in {"AUTHOR_STATED", "INTERPRETER_INFERRED", "UNRESOLVED"}:
            raise ValueError("unsupported claim attribution")
        if self.semantic_frame is not None:
            if not isinstance(self.semantic_frame, ClaimFrame):
                raise ValueError("semantic_frame must be a ClaimFrame or None")
            self.semantic_frame.validate(known_evidence_span_ids)
            if self.semantic_frame.claim_id != self.claim_id:
                raise ValueError("semantic frame claim_id must match candidate claim_id")
            if not set(self.semantic_frame.evidence_span_ids).issubset(self.evidence_span_ids):
                raise ValueError("semantic frame evidence must be included in claim evidence")


@dataclass(frozen=True)
class RelationCandidate:
    relation_id: str
    subject_concept_id: str
    predicate: str
    object_concept_id: str
    evidence_span_ids: tuple[str, ...]
    status: str = "CANDIDATE"

    def validate(self) -> None:
        _required(self.relation_id, "relation_id")
        _required(self.subject_concept_id, "subject_concept_id")
        _required(self.predicate, "relation predicate")
        _required(self.object_concept_id, "object_concept_id")
        if not isinstance(self.evidence_span_ids, tuple) or not self.evidence_span_ids:
            raise ValueError("relation requires evidence span references")
        if any(not isinstance(x, str) or not x.strip() for x in self.evidence_span_ids):
            raise ValueError("relation evidence span IDs must be non-empty strings")
        if len(set(self.evidence_span_ids)) != len(self.evidence_span_ids):
            raise ValueError("relation evidence span IDs must be unique")
        if self.status != "CANDIDATE":
            raise ValueError("article interpretation cannot promote relations")


@dataclass(frozen=True)
class ArticleInterpretation:
    article_id: str
    interpreter_id: str
    interpreter_version: str
    spans: tuple[ArticleEvidenceSpan, ...]
    concepts: tuple[ConceptCandidate, ...]
    claims: tuple[ClaimCandidate, ...]
    relations: tuple[RelationCandidate, ...]
    claim_relations: tuple[ClaimRelationCandidate, ...] = ()
    argument_structure: ArgumentStructure = ArgumentStructure()

    def validate(self, article: Observation) -> None:
        article.validate()
        _required(self.article_id, "article_id")
        _required(self.interpreter_id, "interpreter_id")
        _required(self.interpreter_version, "interpreter_version")
        if self.article_id != article.observation_id:
            raise ValueError("interpretation references a different article")
        for name, values in (
            ("spans", self.spans), ("concepts", self.concepts),
            ("claims", self.claims), ("relations", self.relations),
            ("claim_relations", self.claim_relations),
        ):
            if not isinstance(values, tuple):
                raise ValueError(f"{name} must be a tuple")

        spans = _unique_ids(self.spans, "span_id")
        concepts = _unique_ids(self.concepts, "concept_id")
        _unique_ids(self.claims, "claim_id")
        _unique_ids(self.relations, "relation_id")

        for span in self.spans:
            span.validate(article)
        for concept in self.concepts:
            concept.validate()
            if set(concept.evidence_span_ids) - spans.keys():
                raise ValueError("concept references an unknown evidence span")
        for claim in self.claims:
            claim.validate(set(spans.keys()))
            if set(claim.evidence_span_ids) - spans.keys():
                raise ValueError("claim references an unknown evidence span")
            if set(claim.concept_ids) - concepts.keys():
                raise ValueError("claim references an unknown concept")
        for relation in self.relations:
            relation.validate()
            if relation.subject_concept_id not in concepts or relation.object_concept_id not in concepts:
                raise ValueError("relation references an unknown concept")
            if set(relation.evidence_span_ids) - spans.keys():
                raise ValueError("relation references an unknown evidence span")
        claim_ids = set(_unique_ids(self.claims, "claim_id"))
        ClaimRelationGraph(self.claim_relations).validate(claim_ids, set(spans))
        if not isinstance(self.argument_structure, ArgumentStructure):
            raise ValueError("argument_structure must be an ArgumentStructure")
        self.argument_structure.validate(claim_ids, set(spans))

    def to_dict(self) -> dict:
        return {
            "schema_version": 1,
            "article_id": self.article_id,
            "interpreter_id": self.interpreter_id,
            "interpreter_version": self.interpreter_version,
            "spans": [asdict(item) for item in self.spans],
            "concepts": [asdict(item) for item in self.concepts],
            "claims": [
                {**asdict(item), "semantic_frame": (
                    item.semantic_frame.to_dict() if item.semantic_frame is not None else None
                )}
                for item in self.claims
            ],
            "relations": [asdict(item) for item in self.relations],
            "claim_relations": [asdict(item) for item in self.claim_relations],
            "argument_structure": self.argument_structure.to_dict(),
        }


@runtime_checkable
class ArticleInterpreter(Protocol):
    """Replaceable semantic adapter; implementations may call local or remote models."""

    interpreter_id: str
    interpreter_version: str

    def interpret(self, article: Observation) -> ArticleInterpretation:
        """Return source-grounded candidate interpretations for one article."""
        ...


def interpret_article(
    article: Observation, interpreter: ArticleInterpreter
) -> ArticleInterpretation:
    """Run one injected interpreter and validate all source/provenance references."""
    article.validate()
    if not isinstance(interpreter, ArticleInterpreter):
        raise TypeError("interpreter must implement the ArticleInterpreter protocol")
    result = interpreter.interpret(article)
    if not isinstance(result, ArticleInterpretation):
        raise TypeError("interpreter must return ArticleInterpretation")
    result.validate(article)
    if result.interpreter_id != interpreter.interpreter_id:
        raise ValueError("interpreter identity does not match result")
    if result.interpreter_version != interpreter.interpreter_version:
        raise ValueError("interpreter version does not match result")
    return result
