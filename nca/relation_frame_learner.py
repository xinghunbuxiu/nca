"""Learn auditable ordered predicate-argument frames from raw observations.

This is a structural relation-trace learner, not a semantic-role parser.
It preserves the observed left/right argument order and never assigns agent/patient labels.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class ArgumentSpan:
    surface: str
    start: int
    end: int


@dataclass(frozen=True)
class RelationOccurrence:
    observation_id: str
    predicate: str
    predicate_start: int
    predicate_end: int
    left_argument: ArgumentSpan
    right_argument: ArgumentSpan
    raw_text: str

    def to_dict(self) -> dict:
        return asdict(self)


class RelationFrameLearner:
    """Extract ordered argument frames and test structural transfer."""

    def __init__(self) -> None:
        self._predicates: tuple[str, ...] = ()
        self._arguments: tuple[str, ...] = ()
        self._training_occurrences: tuple[RelationOccurrence, ...] = ()
        self._fitted = False

    @staticmethod
    def _validate_candidates(values: Sequence[str], name: str) -> tuple[str, ...]:
        if isinstance(values, (str, bytes)) or not isinstance(values, Sequence) or not values:
            raise ValueError(f"{name} must be a non-empty sequence")
        result = tuple(values)
        if any(not isinstance(x, str) or not x for x in result):
            raise ValueError(f"{name} must contain non-empty strings")
        if len(result) != len(set(result)):
            raise ValueError(f"{name} must contain unique strings")
        return result

    @staticmethod
    def _mentions(text: str, surfaces: tuple[str, ...]) -> list[ArgumentSpan]:
        found = []
        for surface in surfaces:
            start = 0
            while True:
                pos = text.find(surface, start)
                if pos < 0:
                    break
                found.append(ArgumentSpan(surface, pos, pos + len(surface)))
                start = pos + 1
        return sorted(found, key=lambda x: (x.start, x.end, x.surface))

    def _extract(self, observation_id: str, text: str) -> list[RelationOccurrence]:
        mentions = self._mentions(text, self._arguments)
        output = []
        for predicate in self._predicates:
            start = 0
            while True:
                pos = text.find(predicate, start)
                if pos < 0:
                    break
                end = pos + len(predicate)
                left = [m for m in mentions if m.end <= pos]
                right = [m for m in mentions if m.start >= end]
                if left and right:
                    # Nearest non-overlapping argument mentions; ties are deterministic.
                    lhs = max(left, key=lambda m: (m.end, -m.start, m.surface))
                    rhs = min(right, key=lambda m: (m.start, m.end, m.surface))
                    if lhs.start < rhs.start:
                        output.append(RelationOccurrence(
                            observation_id, predicate, pos, end, lhs, rhs, text
                        ))
                start = pos + 1
        return output

    def fit(self, observations: Mapping[str, str], *,
            predicates: Sequence[str], arguments: Sequence[str]) -> dict:
        if not isinstance(observations, Mapping) or not observations:
            raise ValueError("observations must be a non-empty ID-to-text mapping")
        for oid, text in observations.items():
            if not isinstance(oid, str) or not oid.strip() or not isinstance(text, str) or not text:
                raise ValueError("observation IDs and raw text must be non-empty")
        self._predicates = self._validate_candidates(predicates, "predicates")
        self._arguments = self._validate_candidates(arguments, "arguments")
        traces = []
        for oid, text in sorted(observations.items()):
            traces.extend(self._extract(oid, text))
        self._training_occurrences = tuple(traces)
        self._fitted = True
        by_predicate = {}
        for item in traces:
            by_predicate[item.predicate] = by_predicate.get(item.predicate, 0) + 1
        return {
            "observation_count": len(observations),
            "predicate_count": len(self._predicates),
            "argument_candidate_count": len(self._arguments),
            "relation_occurrence_count": len(traces),
            "predicate_occurrence_counts": dict(sorted(by_predicate.items())),
            "representation": "ordered-left-argument/predicate/right-argument",
            "semantic_role_labels_used": False,
        }

    def analyze(self, observation_id: str, raw_text: str, *,
                additional_arguments: Sequence[str] = ()) -> dict:
        if not self._fitted:
            raise ValueError("fit must be called before analyze")
        if not isinstance(observation_id, str) or not observation_id.strip():
            raise ValueError("observation_id must be non-empty")
        if not isinstance(raw_text, str) or not raw_text:
            raise ValueError("raw_text must be non-empty")
        extra = tuple(additional_arguments)
        if any(not isinstance(x, str) or not x for x in extra):
            raise ValueError("additional arguments must be non-empty strings")
        surfaces = tuple(dict.fromkeys(self._arguments + extra))
        mentions = self._mentions(raw_text, surfaces)
        traces = []
        for predicate in self._predicates:
            start = 0
            while True:
                pos = raw_text.find(predicate, start)
                if pos < 0:
                    break
                end = pos + len(predicate)
                left = [m for m in mentions if m.end <= pos]
                right = [m for m in mentions if m.start >= end]
                if left and right:
                    lhs = max(left, key=lambda m: (m.end, -m.start, m.surface))
                    rhs = min(right, key=lambda m: (m.start, m.end, m.surface))
                    if lhs.start < rhs.start:
                        traces.append(RelationOccurrence(
                            observation_id, predicate, pos, end, lhs, rhs, raw_text
                        ))
                start = pos + 1
        return {
            "observation_id": observation_id,
            "raw_text": raw_text,
            "traces": [x.to_dict() for x in traces],
            "diagnostics": {
                "trace_count": len(traces),
                "unparsed_predicates": [
                    p for p in self._predicates if p in raw_text and
                    not any(x.predicate == p for x in traces)
                ],
                "role_interpretation": "NOT_ASSIGNED",
            },
        }

    def training_traces(self) -> list[dict]:
        if not self._fitted:
            raise ValueError("fit must be called before training_traces")
        return [x.to_dict() for x in self._training_occurrences]
