"""Explicit semantic frame contract for model-produced claim interpretations.

This module validates a proposed frame; it does not extract semantics. Missing
information stays None/UNKNOWN and must never be filled by lexical heuristics.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal


Polarity = Literal["POSITIVE", "NEGATIVE", "UNKNOWN"]
Modality = Literal["ASSERTED", "POSSIBLE", "NECESSARY", "PERMITTED", "UNKNOWN"]
RelationKind = Literal["CAUSAL", "CORRELATIONAL", "DEFINITIONAL", "OTHER", "UNKNOWN"]
Comparator = Literal["EQ", "GT", "GTE", "LT", "LTE", "APPROX", "RANGE", "UNKNOWN"]


@dataclass(frozen=True)
class QuantitativeQualifier:
    value: str
    comparator: Comparator = "UNKNOWN"
    unit: str | None = None

    def validate(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("quantitative value must be a non-empty string")
        if self.comparator not in {"EQ", "GT", "GTE", "LT", "LTE", "APPROX", "RANGE", "UNKNOWN"}:
            raise ValueError("unsupported quantitative comparator")
        if self.unit is not None and (not isinstance(self.unit, str) or not self.unit.strip()):
            raise ValueError("unit must be None or a non-empty string")


@dataclass(frozen=True)
class ClaimFrame:
    """A source-grounded semantic proposal; None means not specified in source."""

    claim_id: str
    subject: str | None
    predicate: str | None
    object: str | None
    polarity: Polarity
    modality: Modality
    conditions: tuple[str, ...]
    population_scope: str | None
    temporal_scope: str | None
    quantitative_qualifiers: tuple[QuantitativeQualifier, ...]
    relation_kind: RelationKind
    evidence_span_ids: tuple[str, ...]
    unresolved_questions: tuple[str, ...] = ()

    def validate(self, known_evidence_span_ids: set[str] | None = None) -> None:
        if not isinstance(self.claim_id, str) or not self.claim_id.strip():
            raise ValueError("claim_id must be a non-empty string")
        for name in ("subject", "predicate", "object", "population_scope", "temporal_scope"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{name} must be None or a non-empty string")
        if self.polarity not in {"POSITIVE", "NEGATIVE", "UNKNOWN"}:
            raise ValueError("unsupported polarity")
        if self.modality not in {"ASSERTED", "POSSIBLE", "NECESSARY", "PERMITTED", "UNKNOWN"}:
            raise ValueError("unsupported modality")
        if self.relation_kind not in {"CAUSAL", "CORRELATIONAL", "DEFINITIONAL", "OTHER", "UNKNOWN"}:
            raise ValueError("unsupported relation_kind")
        for name, values in (("conditions", self.conditions), ("evidence_span_ids", self.evidence_span_ids),
                             ("unresolved_questions", self.unresolved_questions)):
            if not isinstance(values, tuple):
                raise ValueError(f"{name} must be a tuple")
            if any(not isinstance(x, str) or not x.strip() for x in values):
                raise ValueError(f"{name} must contain non-empty strings")
            if len(values) != len(set(values)):
                raise ValueError(f"{name} must not contain duplicates")
        if not self.evidence_span_ids:
            raise ValueError("claim frame requires source evidence")
        if known_evidence_span_ids is not None and set(self.evidence_span_ids) - known_evidence_span_ids:
            raise ValueError("claim frame references unknown evidence spans")
        if not isinstance(self.quantitative_qualifiers, tuple):
            raise ValueError("quantitative_qualifiers must be a tuple")
        for item in self.quantitative_qualifiers:
            if not isinstance(item, QuantitativeQualifier):
                raise ValueError("quantitative qualifiers must be QuantitativeQualifier values")
            item.validate()

    def to_dict(self) -> dict:
        self.validate()
        return {"schema_version": 1, **asdict(self)}
