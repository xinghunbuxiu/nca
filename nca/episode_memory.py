"""Append-only, portable episodic memory with explicit provenance links.

The ledger stores what the individual perceived, received, requested, inferred,
and later reassessed. It does not claim that a recorded statement is true.
"""
from __future__ import annotations

import json
from uuid import uuid4
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping


class EpisodeEventType(str, Enum):
    PERCEPTION = "PERCEPTION"
    SENSORY_SIGNAL = "SENSORY_SIGNAL"
    COMMUNICATION = "COMMUNICATION"
    REFERENCE_ATTEMPT = "REFERENCE_ATTEMPT"
    CLARIFICATION_REQUEST = "CLARIFICATION_REQUEST"
    GESTURE_OBSERVATION = "GESTURE_OBSERVATION"
    INTERPRETATION = "INTERPRETATION"
    REASSESSMENT = "REASSESSMENT"
    EVIDENCE_ASSESSMENT = "EVIDENCE_ASSESSMENT"
    TEMPORAL_EXPECTATION = "TEMPORAL_EXPECTATION"
    MEMORY_RETRIEVAL = "MEMORY_RETRIEVAL"
    MEMORY_ENCODING = "MEMORY_ENCODING"
    COGNITIVE_TIME_ADVANCED = "COGNITIVE_TIME_ADVANCED"
    SOURCE_ORIGIN = "SOURCE_ORIGIN"
    SOURCE_STATUS_CHANGE = "SOURCE_STATUS_CHANGE"
    INPUT = "INPUT"
    PARSED_PROPOSITION = "PARSED_PROPOSITION"
    KNOWLEDGE_CANDIDATE = "KNOWLEDGE_CANDIDATE"
    KNOWLEDGE_REVISION = "KNOWLEDGE_REVISION"
    UNDERSTANDING_QUERY = "UNDERSTANDING_QUERY"
    INFERENCE = "INFERENCE"


class EvidenceSource(str, Enum):
    SELF_PERCEPTION = "SELF_PERCEPTION"
    RECEIVED_COMMUNICATION = "RECEIVED_COMMUNICATION"
    OBSERVED_GESTURE = "OBSERVED_GESTURE"
    INTERNAL_INFERENCE = "INTERNAL_INFERENCE"
    SYSTEM_ACTION = "SYSTEM_ACTION"
    USER_INPUT = "USER_INPUT"
    EXTERNAL_MATERIAL = "EXTERNAL_MATERIAL"


@dataclass(frozen=True)
class EpisodeEvent:
    event_id: str
    sequence: int
    event_type: EpisodeEventType
    source: EvidenceSource
    parent_event_ids: tuple[str, ...]
    payload_json: str

    @property
    def payload(self) -> dict[str, Any]:
        """Return a fresh decoded copy; callers cannot mutate stored history.""" 
        return json.loads(self.payload_json)


class EpisodeLedger:
    """Versioned append-only event history with a validated provenance DAG."""

    SCHEMA_VERSION = 2
    _FORBIDDEN_KEYS = {
        "world_entity_id",
        "intended_target",
        "speaker_private_state",
        "hidden_world_state",
    }

    def __init__(self, *, origin_namespace: str | None = None) -> None:
        if origin_namespace is None:
            origin_namespace = uuid4().hex
        if not isinstance(origin_namespace, str) or not origin_namespace.strip():
            raise ValueError("origin_namespace must be a non-empty string")
        self.origin_namespace = origin_namespace
        self._events: list[EpisodeEvent] = []
        self._by_id: dict[str, EpisodeEvent] = {}

    @property
    def events(self) -> tuple[EpisodeEvent, ...]:
        return tuple(self._events)

    def get(self, event_id: str) -> EpisodeEvent:
        return self._by_id[event_id]

    def evidence_origin_ids(self, event_id: str) -> tuple[str, ...]:
        """Resolve explicit evidence lineage without treating temporal parents as origins."""
        def resolve(current: EpisodeEvent, visiting: set[str]) -> set[str]:
            if current.event_id in visiting:
                raise ValueError("cyclic evidence origin lineage")
            visiting.add(current.event_id)
            payload = current.payload
            inherited = payload.get("evidence_origin_event_ids", [])
            external = payload.get("external_evidence_origin_event_ids", [])
            for field_name, values in (("evidence_origin_event_ids", inherited),
                                       ("external_evidence_origin_event_ids", external)):
                if not isinstance(values, list):
                    raise ValueError(f"{field_name} must be a list")
                if any(not isinstance(item, str) or not item.strip() for item in values):
                    raise ValueError(f"{field_name} must contain non-empty strings")
                if len(values) != len(set(values)):
                    raise ValueError(f"{field_name} must contain unique IDs")

            origins: set[str] = set(external)
            for origin_id in inherited:
                origin = self._by_id.get(origin_id)
                if origin is None:
                    raise KeyError(f"unknown local evidence origin event: {origin_id}")
                if origin.sequence >= current.sequence:
                    raise ValueError(
                        "evidence origin references must point to an earlier event"
                    )
                origins.update(resolve(origin, visiting))
            if not inherited and not external and current.event_type in (
                EpisodeEventType.PERCEPTION, EpisodeEventType.SENSORY_SIGNAL,
                EpisodeEventType.GESTURE_OBSERVATION, EpisodeEventType.SOURCE_ORIGIN,
                EpisodeEventType.INPUT
            ):
                origins.add(f"{self.origin_namespace}:{current.event_id}")
            visiting.remove(current.event_id)
            return origins

        return tuple(sorted(resolve(self.get(event_id), set())))

    def children_of(self, event_id: str) -> tuple[EpisodeEvent, ...]:
        if event_id not in self._by_id:
            raise KeyError(event_id)
        return tuple(
            event for event in self._events if event_id in event.parent_event_ids
        )

    @classmethod
    def _check_forbidden_keys(cls, value: Any) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                if str(key).strip().lower() in cls._FORBIDDEN_KEYS:
                    raise ValueError(f"forbidden private/hidden field: {key}")
                cls._check_forbidden_keys(item)
        elif isinstance(value, list):
            for item in value:
                cls._check_forbidden_keys(item)

    def append(
        self,
        *,
        event_id: str,
        event_type: EpisodeEventType,
        source: EvidenceSource,
        payload: Mapping[str, Any],
        parent_event_ids: tuple[str, ...] = (),
    ) -> EpisodeEvent:
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event_id must be non-empty")
        if event_id in self._by_id:
            raise ValueError(f"duplicate event_id: {event_id}")
        if not isinstance(event_type, EpisodeEventType):
            raise TypeError("event_type must be an EpisodeEventType")
        if not isinstance(source, EvidenceSource):
            raise TypeError("source must be an EvidenceSource")
        if not isinstance(payload, Mapping):
            raise TypeError("payload must be a mapping")
        if not isinstance(parent_event_ids, tuple):
            raise TypeError("parent_event_ids must be a tuple")
        if len(parent_event_ids) != len(set(parent_event_ids)):
            raise ValueError("parent event IDs must be unique")
        missing = [item for item in parent_event_ids if item not in self._by_id]
        if missing:
            raise KeyError(f"unknown parent event IDs: {missing}")
        copied_payload = dict(payload)
        external_origins = copied_payload.get("external_evidence_origin_event_ids")
        if external_origins is not None:
            if not isinstance(external_origins, list):
                raise ValueError("external_evidence_origin_event_ids must be a list")
            if any(not isinstance(item, str) or not item.strip() for item in external_origins):
                raise ValueError("external evidence origin IDs must be non-empty strings")
            if len(external_origins) != len(set(external_origins)):
                raise ValueError("external evidence origin IDs must be unique")
        self._check_forbidden_keys(copied_payload)
        try:
            payload_json = json.dumps(
                copied_payload, ensure_ascii=False, sort_keys=True,
                separators=(",", ":"), allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"payload must be finite JSON data: {exc}") from exc

        event = EpisodeEvent(
            event_id=event_id,
            sequence=len(self._events),
            event_type=event_type,
            source=source,
            parent_event_ids=parent_event_ids,
            payload_json=payload_json,
        )
        self._events.append(event)
        self._by_id[event_id] = event
        return event

    def to_json(self) -> str:
        document = {
            "schema_version": self.SCHEMA_VERSION,
            "origin_namespace": self.origin_namespace,
            "events": [
                {
                    "event_id": event.event_id,
                    "sequence": event.sequence,
                    "event_type": event.event_type.value,
                    "source": event.source.value,
                    "parent_event_ids": list(event.parent_event_ids),
                    "payload": event.payload,
                }
                for event in self._events
            ],
        }
        return json.dumps(
            document, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )

    @classmethod
    def from_json(cls, content: str) -> "EpisodeLedger":
        try:
            document = json.loads(content)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid episode JSON") from exc
        if not isinstance(document, dict) or document.get("schema_version") != cls.SCHEMA_VERSION:
            raise ValueError("unsupported episode schema version")
        rows = document.get("events")
        if not isinstance(rows, list):
            raise ValueError("events must be a list")
        namespace = document.get("origin_namespace")
        if not isinstance(namespace, str) or not namespace.strip():
            raise ValueError("origin_namespace must be a non-empty string")
        ledger = cls(origin_namespace=namespace)
        for expected_sequence, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError("each event must be an object")
            if row.get("sequence") != expected_sequence:
                raise ValueError("event sequence must be contiguous and ordered")
            parents = row.get("parent_event_ids")
            if not isinstance(parents, list):
                raise ValueError("parent_event_ids must be a list")
            ledger.append(
                event_id=row.get("event_id"),
                event_type=EpisodeEventType(row.get("event_type")),
                source=EvidenceSource(row.get("source")),
                payload=row.get("payload"),
                parent_event_ids=tuple(parents),
            )
        return ledger
