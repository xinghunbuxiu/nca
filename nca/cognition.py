"""Domain-neutral observation and representation primitives.

This module preserves raw inputs separately from interpretations. It does not
infer meaning, decide truth, or promote representations into knowledge.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Iterable


@dataclass(frozen=True)
class Observation:
    observation_id: str
    content: str
    source_id: str
    modality: str = "text"
    content_sha256: str = ""

    @classmethod
    def create(
        cls, observation_id: str, content: str, source_id: str,
        modality: str = "text",
    ) -> "Observation":
        _required(observation_id, "observation_id")
        _required(content, "content")
        _required(source_id, "source_id")
        _required(modality, "modality")
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return cls(observation_id, content, source_id, modality, digest)

    def validate(self) -> None:
        expected = hashlib.sha256(self.content.encode("utf-8")).hexdigest()
        if self.content_sha256 != expected:
            raise ValueError("observation content hash mismatch")


@dataclass(frozen=True)
class Representation:
    representation_id: str
    observation_id: str
    kind: str
    value: str
    start: int
    end: int
    status: str = "CANDIDATE"

    def validate(self, observation: Observation) -> None:
        _required(self.representation_id, "representation_id")
        _required(self.observation_id, "observation_id")
        _required(self.kind, "kind")
        _required(self.value, "value")
        if self.observation_id != observation.observation_id:
            raise ValueError("representation references a different observation")
        if type(self.start) is not int or type(self.end) is not int:
            raise ValueError("span offsets must be integers")
        if self.start < 0 or self.end <= self.start or self.end > len(observation.content):
            raise ValueError("representation span is outside observation")
        if observation.content[self.start:self.end] != self.value:
            raise ValueError("representation value does not match source span")
        if self.status != "CANDIDATE":
            raise ValueError("foundation representations must remain CANDIDATE")


class CognitiveRecord:
    """Append-only in-memory store for raw observations and candidate views."""

    def __init__(
        self,
        observations: Iterable[Observation] = (),
        representations: Iterable[Representation] = (),
    ) -> None:
        self._observations: dict[str, Observation] = {}
        self._representations: dict[str, Representation] = {}
        for observation in observations:
            self.add_observation(observation)
        for representation in representations:
            self.add_representation(representation)

    @property
    def observations(self) -> tuple[Observation, ...]:
        return tuple(self._observations.values())

    @property
    def representations(self) -> tuple[Representation, ...]:
        return tuple(self._representations.values())

    def add_observation(self, observation: Observation) -> bool:
        observation.validate()
        existing = self._observations.get(observation.observation_id)
        if existing is not None:
            if existing != observation:
                raise ValueError("observation_id already exists with different content")
            return False
        self._observations[observation.observation_id] = observation
        return True

    def add_representation(self, representation: Representation) -> bool:
        observation = self._observations.get(representation.observation_id)
        if observation is None:
            raise ValueError("representation requires an existing observation")
        # Enforce append-only identity before validating a conflicting payload.
        # Exact retries are idempotent; a reused ID can never be reinterpreted.
        existing = self._representations.get(representation.representation_id)
        if existing is not None:
            if existing != representation:
                raise ValueError("representation_id already exists with different content")
            return False
        representation.validate(observation)
        self._representations[representation.representation_id] = representation
        return True

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "observations": [asdict(item) for item in self.observations],
            "representations": [asdict(item) for item in self.representations],
        }

    @classmethod
    def restore(cls, payload: dict) -> "CognitiveRecord":
        if not isinstance(payload, dict) or type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
            raise ValueError("unsupported cognitive record schema")
        if not isinstance(payload.get("observations"), list) or not isinstance(payload.get("representations"), list):
            raise ValueError("snapshot requires observation and representation lists")
        observations = []
        for row in payload["observations"]:
            if not isinstance(row, dict) or set(row) != {
                "observation_id", "content", "source_id", "modality", "content_sha256"
            }:
                raise ValueError("invalid observation record")
            observations.append(Observation(**row))
        representations = []
        for row in payload["representations"]:
            if not isinstance(row, dict) or set(row) != {
                "representation_id", "observation_id", "kind", "value", "start", "end", "status"
            }:
                raise ValueError("invalid representation record")
            representations.append(Representation(**row))
        return cls(observations, representations)


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
