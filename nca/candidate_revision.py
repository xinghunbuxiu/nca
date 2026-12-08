"""Append-only, evidence-driven candidate revision history.

A prediction match/challenge updates a candidate's derived status without
rewriting prior revisions. Statuses are local to the recorded test scope;
they are not truth or verification claims.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

from nca.cognition import Observation


@dataclass(frozen=True)
class CandidateSpec:
    candidate_id: str
    model_version: str
    scope: str

    def validate(self) -> None:
        for name in ("candidate_id", "model_version", "scope"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class CandidateRevisionEvent:
    event_id: str
    candidate_id: str
    test_id: str
    observation: Observation
    predicted_outcome: str
    observed_outcome: str

    def validate(self) -> None:
        for name in ("event_id", "candidate_id", "test_id",
                     "predicted_outcome", "observed_outcome"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.observation, Observation):
            raise ValueError("observation must be an Observation")
        self.observation.validate()


@dataclass(frozen=True)
class CandidateRevision:
    revision_id: str
    candidate_id: str
    version: int
    previous_revision_id: str | None
    event_id: str | None
    relation: str | None
    status: str
    support_count: int
    challenge_count: int


class CandidateRevisionLedger:
    """Deterministic event replay and immutable per-candidate revisions."""

    STATUSES = frozenset({"CANDIDATE", "SUPPORTED", "CHALLENGED", "CONFLICTED"})

    def __init__(self, candidates: Iterable[CandidateSpec] = (),
                 events: Iterable[CandidateRevisionEvent] = ()) -> None:
        self._candidates: dict[str, CandidateSpec] = {}
        self._events: dict[str, CandidateRevisionEvent] = {}
        self._revisions: dict[str, list[CandidateRevision]] = {}
        for candidate in candidates:
            self.add_candidate(candidate)
        for event in events:
            self.append(event)

    @property
    def candidates(self) -> tuple[CandidateSpec, ...]:
        return tuple(self._candidates.values())

    @property
    def events(self) -> tuple[CandidateRevisionEvent, ...]:
        return tuple(self._events.values())

    def add_candidate(self, candidate: CandidateSpec) -> bool:
        candidate.validate()
        old = self._candidates.get(candidate.candidate_id)
        if old is not None:
            if old != candidate:
                raise ValueError("candidate_id already exists with different content")
            return False
        self._candidates[candidate.candidate_id] = candidate
        self._revisions[candidate.candidate_id] = [
            CandidateRevision(
                revision_id=f"{candidate.candidate_id}:r0",
                candidate_id=candidate.candidate_id,
                version=0,
                previous_revision_id=None,
                event_id=None,
                relation=None,
                status="CANDIDATE",
                support_count=0,
                challenge_count=0,
            )
        ]
        return True

    def append(self, event: CandidateRevisionEvent) -> bool:
        event.validate()
        if event.candidate_id not in self._candidates:
            raise ValueError("event requires an existing candidate")
        old_event = self._events.get(event.event_id)
        if old_event is not None:
            if old_event != event:
                raise ValueError("event_id already exists with different content")
            return False

        history = self._revisions[event.candidate_id]
        previous = history[-1]
        relation = ("SUPPORTS" if event.predicted_outcome == event.observed_outcome
                    else "CHALLENGES")
        supports = previous.support_count + (relation == "SUPPORTS")
        challenges = previous.challenge_count + (relation == "CHALLENGES")
        if supports and challenges:
            status = "CONFLICTED"
        elif supports:
            status = "SUPPORTED"
        elif challenges:
            status = "CHALLENGED"
        else:
            status = "CANDIDATE"
        revision = CandidateRevision(
            revision_id=f"{event.candidate_id}:r{previous.version + 1}",
            candidate_id=event.candidate_id,
            version=previous.version + 1,
            previous_revision_id=previous.revision_id,
            event_id=event.event_id,
            relation=relation,
            status=status,
            support_count=supports,
            challenge_count=challenges,
        )
        self._events[event.event_id] = event
        history.append(revision)
        return True

    def current(self, candidate_id: str) -> CandidateRevision:
        if candidate_id not in self._revisions:
            raise ValueError("unknown candidate_id")
        return self._revisions[candidate_id][-1]

    def history(self, candidate_id: str) -> tuple[CandidateRevision, ...]:
        if candidate_id not in self._revisions:
            raise ValueError("unknown candidate_id")
        return tuple(self._revisions[candidate_id])

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "candidates": [asdict(item) for item in self.candidates],
            "events": [{
                "event_id": item.event_id,
                "candidate_id": item.candidate_id,
                "test_id": item.test_id,
                "observation": asdict(item.observation),
                "predicted_outcome": item.predicted_outcome,
                "observed_outcome": item.observed_outcome,
            } for item in self.events],
        }

    @classmethod
    def restore(cls, payload: dict) -> "CandidateRevisionLedger":
        if not isinstance(payload, dict) or set(payload) != {
            "schema_version", "candidates", "events"
        } or type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
            raise ValueError("invalid candidate revision snapshot")
        if not isinstance(payload["candidates"], list) or not isinstance(payload["events"], list):
            raise ValueError("snapshot candidates/events must be lists")
        candidates = []
        for row in payload["candidates"]:
            if not isinstance(row, dict) or set(row) != {"candidate_id", "model_version", "scope"}:
                raise ValueError("invalid candidate snapshot row")
            candidates.append(CandidateSpec(**row))
        events = []
        for row in payload["events"]:
            if not isinstance(row, dict) or set(row) != {
                "event_id", "candidate_id", "test_id", "observation",
                "predicted_outcome", "observed_outcome"
            }:
                raise ValueError("invalid revision event row")
            obs = row["observation"]
            if not isinstance(obs, dict) or set(obs) != {
                "observation_id", "content", "source_id", "modality", "content_sha256"
            }:
                raise ValueError("invalid event observation")
            events.append(CandidateRevisionEvent(
                event_id=row["event_id"],
                candidate_id=row["candidate_id"],
                test_id=row["test_id"],
                observation=Observation(**obs),
                predicted_outcome=row["predicted_outcome"],
                observed_outcome=row["observed_outcome"],
            ))
        return cls(candidates, events)
