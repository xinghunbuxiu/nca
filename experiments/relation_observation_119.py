"""Research-only extraction of observable relational structure (Prototype 119).

This adapter preserves lexical evidence. It does not infer a relation's meaning.
"""
from dataclasses import dataclass

from nca.language_understanding import UnderstandingResult


@dataclass(frozen=True)
class LexicalEvidence:
    surface: str
    category: str
    semantic_type: str


@dataclass(frozen=True)
class RelationObservation:
    source: str
    predicate: str
    complement: str
    source_evidence: tuple[LexicalEvidence, ...]
    predicate_evidence: tuple[LexicalEvidence, ...]
    complement_evidence: tuple[LexicalEvidence, ...]
    polarity: bool
    structural_roles: tuple[str, ...] = ("source", "predicate", "complement")


def _evidence_in_span(result: UnderstandingResult, start: int, end: int):
    return tuple(
        LexicalEvidence(token.surface, token.category, token.semantic_type)
        for token in result.tokens
        if token.start >= start and token.end <= end
    )


def extract_relation_observation(result: UnderstandingResult) -> RelationObservation:
    """Extract one supported relation frame without assigning a semantic sense."""
    if len(result.frames) != 1:
        raise ValueError("exactly one semantic frame is required")
    frame = result.frames[0]
    roles = dict(frame.roles)
    source = roles.get("experiencer")
    predicate = roles.get("relation")
    complement = roles.get("target") or roles.get("preferred_action")
    if not source or not predicate or not complement:
        raise ValueError("frame does not expose a supported relation structure")

    text = result.original_text
    source_start = text.find(source)
    predicate_start = text.find(predicate, source_start + len(source))
    complement_start = text.find(complement, predicate_start + len(predicate))
    if min(source_start, predicate_start, complement_start) < 0:
        raise ValueError("role evidence cannot be aligned to source text")

    return RelationObservation(
        source=source,
        predicate=predicate,
        complement=complement,
        source_evidence=_evidence_in_span(result, source_start, source_start + len(source)),
        predicate_evidence=_evidence_in_span(result, predicate_start, predicate_start + len(predicate)),
        complement_evidence=_evidence_in_span(result, complement_start, complement_start + len(complement)),
        polarity=frame.polarity,
    )
