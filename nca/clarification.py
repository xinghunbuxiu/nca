"""Active clarification from receiver-observed pointing evidence.

The protocol requests additional observable evidence when reference resolution
is uncertain. It never reads a speaker's intended/private target. A pointing
gesture is treated as noisy spatial evidence, not ground truth.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import atan2, hypot, isfinite, radians
from typing import Iterable

from nca.referential_interpretation import ReferenceResolution


@dataclass(frozen=True)
class ClarificationRequest:
    request_id: str
    attempt_id: str
    signal_signature: str
    reason: str
    candidate_concept_ids: tuple[str, ...]


@dataclass(frozen=True)
class PerceivedCandidatePosition:
    concept_id: str
    position: tuple[float, float]

    def __post_init__(self) -> None:
        if not isinstance(self.concept_id, str) or not self.concept_id.strip():
            raise ValueError("concept_id must be non-empty")
        _validate_point(self.position, "position")


@dataclass(frozen=True)
class PointingObservation:
    event_id: str
    request_id: str
    context_signature: str
    origin: tuple[float, float]
    direction: tuple[float, float]
    candidates: tuple[PerceivedCandidatePosition, ...]

    def __post_init__(self) -> None:
        for name in ("event_id", "request_id", "context_signature"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        _validate_point(self.origin, "origin")
        _validate_point(self.direction, "direction")
        if hypot(*self.direction) == 0:
            raise ValueError("pointing direction must be non-zero")
        if any(not isinstance(item, PerceivedCandidatePosition) for item in self.candidates):
            raise TypeError("candidates must be PerceivedCandidatePosition instances")
        ids = [item.concept_id for item in self.candidates]
        if len(ids) != len(set(ids)):
            raise ValueError("candidate concept IDs must be unique")


@dataclass(frozen=True)
class PointingMatch:
    concept_id: str
    angle_degrees: float


@dataclass(frozen=True)
class ClarificationResult:
    request_id: str
    event_id: str
    context_signature: str
    status: str
    concept_id: str | None
    matches: tuple[PointingMatch, ...]


def _validate_point(value: tuple[float, float], name: str) -> None:
    if not isinstance(value, tuple) or len(value) != 2:
        raise ValueError(f"{name} must be a 2D tuple")
    if any(not isinstance(item, (int, float)) or not isfinite(item) for item in value):
        raise ValueError(f"{name} coordinates must be finite numbers")


class ClarificationProtocol:
    """Ask for clarification and interpret only the gesture actually perceived."""

    _REQUESTABLE = {
        "UNRESOLVED",
        "AMBIGUOUS",
        "NO_PERCEIVED_CANDIDATES",
        "NOT_IN_CURRENT_PERCEPTION",
    }

    def __init__(
        self,
        *,
        maximum_angle_degrees: float = 20.0,
        minimum_angular_margin_degrees: float = 5.0,
    ) -> None:
        if not 0 < maximum_angle_degrees < 90:
            raise ValueError("maximum_angle_degrees must be between 0 and 90")
        if not 0 < minimum_angular_margin_degrees < maximum_angle_degrees:
            raise ValueError("minimum_angular_margin_degrees must be positive and below maximum")
        self.maximum_angle_degrees = float(maximum_angle_degrees)
        self.minimum_angular_margin_degrees = float(minimum_angular_margin_degrees)
        self._requests: dict[str, ClarificationRequest] = {}
        self._responses: dict[str, ClarificationResult] = {}
        self._event_ids: set[str] = set()

    @property
    def requests(self) -> tuple[ClarificationRequest, ...]:
        return tuple(self._requests.values())

    @property
    def responses(self) -> tuple[ClarificationResult, ...]:
        return tuple(self._responses.values())

    def request_for(self, resolution: ReferenceResolution, request_id: str) -> ClarificationRequest | None:
        if not isinstance(resolution, ReferenceResolution):
            raise TypeError("resolution must be a ReferenceResolution")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be non-empty")
        if resolution.status not in self._REQUESTABLE:
            return None
        if request_id in self._requests:
            raise ValueError(f"duplicate request_id: {request_id}")
        request = ClarificationRequest(
            request_id=request_id,
            attempt_id=resolution.attempt_id,
            signal_signature=resolution.signal_signature,
            reason=resolution.status,
            candidate_concept_ids=resolution.candidate_concept_ids,
        )
        self._requests[request_id] = request
        return request

    def observe_pointing(self, observation: PointingObservation) -> ClarificationResult:
        if not isinstance(observation, PointingObservation):
            raise TypeError("observation must be a PointingObservation")
        if observation.request_id not in self._requests:
            raise KeyError(observation.request_id)
        if observation.event_id in self._event_ids:
            raise ValueError(f"duplicate event_id: {observation.event_id}")
        if observation.request_id in self._responses:
            raise ValueError(f"request already has a response: {observation.request_id}")
        self._event_ids.add(observation.event_id)

        ox, oy = observation.origin
        dx, dy = observation.direction
        direction_length = hypot(dx, dy)
        dx, dy = dx / direction_length, dy / direction_length
        matches: list[PointingMatch] = []
        for candidate in observation.candidates:
            vx = candidate.position[0] - ox
            vy = candidate.position[1] - oy
            distance = hypot(vx, vy)
            if distance == 0:
                continue
            projection = vx * dx + vy * dy
            if projection <= 0:
                continue
            cross = dx * vy - dy * vx
            angle = abs(atan2(cross, projection)) * 180.0 / 3.141592653589793
            if angle <= self.maximum_angle_degrees:
                matches.append(PointingMatch(candidate.concept_id, angle))

        matches.sort(key=lambda item: (item.angle_degrees, item.concept_id))
        if not matches:
            status, concept_id = "INSUFFICIENT_GESTURE_EVIDENCE", None
        elif (len(matches) > 1 and
              matches[1].angle_degrees - matches[0].angle_degrees
              < self.minimum_angular_margin_degrees):
            status, concept_id = "AMBIGUOUS_GESTURE", None
        else:
            status, concept_id = "CLARIFIED", matches[0].concept_id

        result = ClarificationResult(
            request_id=observation.request_id,
            event_id=observation.event_id,
            context_signature=observation.context_signature,
            status=status,
            concept_id=concept_id,
            matches=tuple(matches),
        )
        self._responses[observation.request_id] = result
        return result
