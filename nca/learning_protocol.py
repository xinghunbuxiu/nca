"""Domain-neutral learning-task protocol and append-only event ledger.

The protocol separates the learning method, the user's objective, and source
materials. It coordinates and records work; it does not perform semantic
understanding, invent hypotheses, or claim mastery.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

from nca.cognition import Observation


@dataclass(frozen=True)
class LearningProtocol:
    protocol_id: str
    version: str
    stages: tuple[str, ...]

    def validate(self) -> None:
        for name in ("protocol_id", "version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.stages, tuple) or not self.stages:
            raise ValueError("stages must be a non-empty tuple")
        if any(not isinstance(stage, str) or not stage.strip() for stage in self.stages):
            raise ValueError("each stage must be a non-empty string")
        if len(set(self.stages)) != len(self.stages):
            raise ValueError("stage names must be unique")


@dataclass(frozen=True)
class LearningTask:
    task_id: str
    protocol_id: str
    protocol_version: str
    objective: str
    scope: str

    def validate(self) -> None:
        for name in ("task_id", "protocol_id", "protocol_version", "objective", "scope"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class LearningEvent:
    event_id: str
    task_id: str
    event_type: str
    note: str = ""
    stage: str = ""
    observation: Observation | None = None
    evidence_observation_ids: tuple[str, ...] = ()

    def validate(self) -> None:
        for name in ("event_id", "task_id", "event_type"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.event_type not in {
            "MATERIAL_ATTACHED", "STEP_RECORDED", "PAUSED", "RESUMED",
            "BLOCKED", "UNBLOCKED", "CLOSED",
        }:
            raise ValueError("unsupported learning event type")
        if not isinstance(self.note, str) or not isinstance(self.stage, str):
            raise ValueError("note and stage must be strings")
        if not isinstance(self.evidence_observation_ids, tuple):
            raise ValueError("evidence_observation_ids must be a tuple")
        if any(not isinstance(item, str) or not item.strip()
               for item in self.evidence_observation_ids):
            raise ValueError("evidence observation IDs must be non-empty strings")
        if len(set(self.evidence_observation_ids)) != len(self.evidence_observation_ids):
            raise ValueError("evidence observation IDs must be unique")
        if self.event_type == "MATERIAL_ATTACHED":
            if self.observation is None:
                raise ValueError("MATERIAL_ATTACHED requires an observation")
            self.observation.validate()
            if self.stage or self.evidence_observation_ids:
                raise ValueError("material event cannot contain step fields")
        elif self.observation is not None:
            raise ValueError("only MATERIAL_ATTACHED may contain an observation")
        if self.event_type == "STEP_RECORDED":
            if not self.stage.strip():
                raise ValueError("STEP_RECORDED requires a stage")
        elif self.stage or self.evidence_observation_ids:
            raise ValueError("only STEP_RECORDED may contain step fields")
        if self.event_type in {"PAUSED", "BLOCKED", "CLOSED"} and not self.note.strip():
            raise ValueError(f"{self.event_type} requires a reason or note")


@dataclass(frozen=True)
class LearningTaskState:
    task_id: str
    status: str
    event_count: int
    attached_observation_ids: tuple[str, ...]
    completed_stages: tuple[str, ...]
    last_event_id: str | None


class LearningProtocolLedger:
    """In-memory event-sourced task ledger with deterministic replay."""

    def __init__(
        self,
        protocol: LearningProtocol,
        tasks: Iterable[LearningTask] = (),
        events: Iterable[LearningEvent] = (),
    ) -> None:
        protocol.validate()
        self.protocol = protocol
        self._tasks: dict[str, LearningTask] = {}
        self._events: dict[str, LearningEvent] = {}
        self._task_events: dict[str, list[LearningEvent]] = {}
        self._observations: dict[str, dict[str, Observation]] = {}
        for task in tasks:
            self.add_task(task)
        for event in events:
            self.append(event)

    @property
    def tasks(self) -> tuple[LearningTask, ...]:
        return tuple(self._tasks.values())

    @property
    def events(self) -> tuple[LearningEvent, ...]:
        return tuple(self._events.values())

    def add_task(self, task: LearningTask) -> bool:
        task.validate()
        if task.protocol_id != self.protocol.protocol_id or task.protocol_version != self.protocol.version:
            raise ValueError("task protocol identity does not match ledger protocol")
        existing = self._tasks.get(task.task_id)
        if existing is not None:
            if existing != task:
                raise ValueError("task_id already exists with different content")
            return False
        self._tasks[task.task_id] = task
        self._task_events[task.task_id] = []
        self._observations[task.task_id] = {}
        return True

    def append(self, event: LearningEvent) -> bool:
        event.validate()
        if event.task_id not in self._tasks:
            raise ValueError("event requires an existing task")
        existing = self._events.get(event.event_id)
        if existing is not None:
            if existing != event:
                raise ValueError("event_id already exists with different content")
            return False

        state = self.state(event.task_id)
        if state.status == "CLOSED":
            raise ValueError("closed task cannot accept more events")
        if event.event_type == "MATERIAL_ATTACHED":
            if state.status in {"PAUSED", "BLOCKED"}:
                raise ValueError("paused or blocked task cannot accept material")
            observation = event.observation
            assert observation is not None
            prior = self._observations[event.task_id].get(observation.observation_id)
            if prior is not None and prior != observation:
                raise ValueError("observation_id reused with different content")
        elif event.event_type == "STEP_RECORDED":
            if state.status in {"PAUSED", "BLOCKED"}:
                raise ValueError("paused or blocked task cannot record a step")
            missing = set(event.evidence_observation_ids) - set(state.attached_observation_ids)
            if missing:
                raise ValueError("step references unattached observations")
            if event.stage not in self.protocol.stages:
                raise ValueError("step stage is not defined by this protocol")
        elif event.event_type == "PAUSED":
            if state.status not in {"OPEN", "ACTIVE"}:
                raise ValueError("only open or active tasks can be paused")
        elif event.event_type == "RESUMED":
            if state.status != "PAUSED":
                raise ValueError("only paused tasks can be resumed")
        elif event.event_type == "BLOCKED":
            if state.status not in {"OPEN", "ACTIVE"}:
                raise ValueError("only open or active tasks can be blocked")
        elif event.event_type == "UNBLOCKED":
            if state.status != "BLOCKED":
                raise ValueError("only blocked tasks can be unblocked")
        elif event.event_type == "CLOSED":
            if state.status in {"PAUSED", "BLOCKED"}:
                raise ValueError("paused or blocked task must be resumed/unblocked before closing")

        self._events[event.event_id] = event
        self._task_events[event.task_id].append(event)
        if event.event_type == "MATERIAL_ATTACHED":
            observation = event.observation
            assert observation is not None
            self._observations[event.task_id][observation.observation_id] = observation
        return True

    def state(self, task_id: str) -> LearningTaskState:
        if task_id not in self._tasks:
            raise ValueError("unknown task_id")
        events = self._task_events[task_id]
        status = "OPEN"
        resume_status = "OPEN"
        observations: list[str] = []
        stages: list[str] = []
        for event in events:
            if event.event_type == "MATERIAL_ATTACHED":
                observation = event.observation
                assert observation is not None
                if observation.observation_id not in observations:
                    observations.append(observation.observation_id)
                status = "ACTIVE"
            elif event.event_type == "STEP_RECORDED":
                if event.stage not in stages:
                    stages.append(event.stage)
                status = "ACTIVE"
            elif event.event_type == "PAUSED":
                resume_status = status
                status = "PAUSED"
            elif event.event_type == "RESUMED":
                status = resume_status
            elif event.event_type == "BLOCKED":
                resume_status = status
                status = "BLOCKED"
            elif event.event_type == "UNBLOCKED":
                status = resume_status
            elif event.event_type == "CLOSED":
                status = "CLOSED"
        return LearningTaskState(
            task_id=task_id,
            status=status,
            event_count=len(events),
            attached_observation_ids=tuple(observations),
            completed_stages=tuple(stages),
            last_event_id=events[-1].event_id if events else None,
        )

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "protocol": {
                "protocol_id": self.protocol.protocol_id,
                "version": self.protocol.version,
                "stages": list(self.protocol.stages),
            },
            "tasks": [asdict(item) for item in self.tasks],
            "events": [{
                "event_id": item.event_id,
                "task_id": item.task_id,
                "event_type": item.event_type,
                "note": item.note,
                "stage": item.stage,
                "observation": asdict(item.observation) if item.observation else None,
                "evidence_observation_ids": list(item.evidence_observation_ids),
            } for item in self.events],
        }

    @classmethod
    def restore(cls, payload: dict) -> "LearningProtocolLedger":
        if not isinstance(payload, dict) or set(payload) != {
            "schema_version", "protocol", "tasks", "events"
        } or type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
            raise ValueError("invalid learning protocol snapshot")
        protocol_row = payload["protocol"]
        if not isinstance(protocol_row, dict) or set(protocol_row) != {"protocol_id", "version", "stages"}:
            raise ValueError("invalid protocol snapshot")
        if not isinstance(protocol_row["stages"], list):
            raise ValueError("protocol stages must be a list")
        protocol = LearningProtocol(
            protocol_row["protocol_id"], protocol_row["version"], tuple(protocol_row["stages"])
        )
        if not isinstance(payload["tasks"], list) or not isinstance(payload["events"], list):
            raise ValueError("tasks and events must be lists")
        tasks = []
        for row in payload["tasks"]:
            if not isinstance(row, dict) or set(row) != {
                "task_id", "protocol_id", "protocol_version", "objective", "scope"
            }:
                raise ValueError("invalid task snapshot")
            tasks.append(LearningTask(**row))
        events = []
        for row in payload["events"]:
            if not isinstance(row, dict) or set(row) != {
                "event_id", "task_id", "event_type", "note", "stage",
                "observation", "evidence_observation_ids"
            }:
                raise ValueError("invalid event snapshot")
            observation = row["observation"]
            if observation is not None:
                if not isinstance(observation, dict) or set(observation) != {
                    "observation_id", "content", "source_id", "modality", "content_sha256"
                }:
                    raise ValueError("invalid event observation")
                observation = Observation(**observation)
            ids = row["evidence_observation_ids"]
            if not isinstance(ids, list):
                raise ValueError("evidence observation IDs must be a list")
            events.append(LearningEvent(
                event_id=row["event_id"], task_id=row["task_id"],
                event_type=row["event_type"], note=row["note"], stage=row["stage"],
                observation=observation, evidence_observation_ids=tuple(ids),
            ))
        return cls(protocol, tasks, events)
