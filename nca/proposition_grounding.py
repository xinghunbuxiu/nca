"""Typed, inspectable comparison between propositions and local measurements.

This is attribute-level predicate checking, not natural-language understanding,
causal inference, or a claim that a sensor is accurate in the physical world.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import Any, Mapping

from nca.evidence_assessment import EvidencePolarity


class MeasurementOperator(str, Enum):
    EQUAL = "EQUAL"
    GREATER_THAN = "GREATER_THAN"
    GREATER_OR_EQUAL = "GREATER_OR_EQUAL"
    LESS_THAN = "LESS_THAN"
    LESS_OR_EQUAL = "LESS_OR_EQUAL"


@dataclass(frozen=True)
class PerceptualMeasurement:
    attribute: str
    value: float
    unit: str
    confidence: float = 1.0
    modality: str = "unspecified"

    def __post_init__(self) -> None:
        if not isinstance(self.attribute, str) or not self.attribute.strip():
            raise ValueError("attribute must be non-empty")
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise ValueError("unit must be non-empty")
        if not isinstance(self.modality, str) or not self.modality.strip():
            raise ValueError("modality must be non-empty")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not isfinite(self.value):
            raise ValueError("measurement value must be finite numeric data")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be finite and in [0, 1]")

    def to_dict(self) -> dict[str, Any]:
        return {"attribute": self.attribute, "value": self.value, "unit": self.unit, "confidence": self.confidence, "modality": self.modality}


@dataclass(frozen=True)
class ObservableProposition:
    attribute: str
    operator: MeasurementOperator
    value: float
    unit: str

    def __post_init__(self) -> None:
        if not isinstance(self.attribute, str) or not self.attribute.strip():
            raise ValueError("attribute must be non-empty")
        if not isinstance(self.operator, MeasurementOperator):
            raise TypeError("operator must be a MeasurementOperator")
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise ValueError("unit must be non-empty")
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not isfinite(self.value):
            raise ValueError("proposition value must be finite numeric data")

    def to_dict(self) -> dict[str, Any]:
        return {"attribute": self.attribute, "operator": self.operator.value, "value": self.value, "unit": self.unit}


def evaluate_proposition(
    proposition: ObservableProposition,
    measurements: list[Mapping[str, Any]] | tuple[Mapping[str, Any], ...],
    *,
    minimum_confidence: float = 0.7,
    modality: str | None = None,
) -> EvidencePolarity | None:
    """Return SUPPORTS/REFUTES only for one matching reliable measurement.

    Missing, ambiguous, malformed, or low-confidence measurements yield None.
    No unit conversion or semantic aliasing is attempted.
    """
    if not isinstance(proposition, ObservableProposition):
        raise TypeError("proposition must be an ObservableProposition")
    if not 0.0 <= minimum_confidence <= 1.0:
        raise ValueError("minimum_confidence must be in [0, 1]")
    matches = [
        item for item in measurements
        if isinstance(item, Mapping)
        and item.get("attribute") == proposition.attribute
        and item.get("unit") == proposition.unit
        and (modality is None or item.get("modality", "unspecified") == modality)
    ]
    if len(matches) != 1:
        return None
    row = matches[0]
    value = row.get("value")
    confidence = row.get("confidence")
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not isfinite(value) or isinstance(confidence, bool)
            or not isinstance(confidence, (int, float)) or not isfinite(confidence)
            or confidence < minimum_confidence or not 0.0 <= confidence <= 1.0):
        return None
    actual = float(value)
    expected = float(proposition.value)
    checks = {
        MeasurementOperator.EQUAL: actual == expected,
        MeasurementOperator.GREATER_THAN: actual > expected,
        MeasurementOperator.GREATER_OR_EQUAL: actual >= expected,
        MeasurementOperator.LESS_THAN: actual < expected,
        MeasurementOperator.LESS_OR_EQUAL: actual <= expected,
    }
    return EvidencePolarity.SUPPORTS if checks[proposition.operator] else EvidencePolarity.REFUTES


class CrossModalStatus(str, Enum):
    CONVERGENT_SUPPORT = "CONVERGENT_SUPPORT"
    CONVERGENT_REFUTATION = "CONVERGENT_REFUTATION"
    CROSS_MODAL_CONFLICT = "CROSS_MODAL_CONFLICT"
    SINGLE_CHANNEL = "SINGLE_CHANNEL"
    INSUFFICIENT = "INSUFFICIENT"


@dataclass(frozen=True)
class CrossModalAssessment:
    status: CrossModalStatus
    polarity: EvidencePolarity | None
    modality_judgments: tuple[tuple[str, EvidencePolarity | None], ...]
    valid_channel_count: int


def evaluate_cross_modal_proposition(
    proposition: ObservableProposition,
    measurements: list[Mapping[str, Any]] | tuple[Mapping[str, Any], ...],
    *,
    minimum_confidence: float = 0.7,
) -> CrossModalAssessment:
    """Assess channel agreement without treating channels as independent evidence."""
    modalities = sorted({
        str(item.get("modality", "unspecified"))
        for item in measurements
        if isinstance(item, Mapping)
        and item.get("attribute") == proposition.attribute
        and item.get("unit") == proposition.unit
    })
    judgments = tuple(
        (modality, evaluate_proposition(
            proposition, measurements, minimum_confidence=minimum_confidence,
            modality=modality,
        ))
        for modality in modalities
    )
    valid = [judgment for _, judgment in judgments if judgment is not None]
    if not valid:
        return CrossModalAssessment(CrossModalStatus.INSUFFICIENT, None, judgments, 0)
    if len(valid) == 1:
        return CrossModalAssessment(CrossModalStatus.SINGLE_CHANNEL, valid[0], judgments, 1)
    if all(item == EvidencePolarity.SUPPORTS for item in valid):
        return CrossModalAssessment(CrossModalStatus.CONVERGENT_SUPPORT, EvidencePolarity.SUPPORTS, judgments, len(valid))
    if all(item == EvidencePolarity.REFUTES for item in valid):
        return CrossModalAssessment(CrossModalStatus.CONVERGENT_REFUTATION, EvidencePolarity.REFUTES, judgments, len(valid))
    return CrossModalAssessment(CrossModalStatus.CROSS_MODAL_CONFLICT, None, judgments, len(valid))
