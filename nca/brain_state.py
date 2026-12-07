"""Explicit, bounded Brain cognitive-session state machine.

The Brain controller governs cognitive phase transitions. It does not contain
domain knowledge, generate hypotheses, or execute model code by itself.
"""
from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from typing import Any, Protocol


STATES = {
    "CREATED", "OBSERVING", "HYPOTHESIZING", "PLANNING", "EXECUTING",
    "EVALUATING", "LEARNING", "REVISING", "NEEDS_INPUT", "COMPLETED", "FAILED",
}

TRANSITIONS = {
    "CREATED": {"OBSERVING", "FAILED"},
    "OBSERVING": {"HYPOTHESIZING", "NEEDS_INPUT", "FAILED"},
    "HYPOTHESIZING": {"PLANNING", "NEEDS_INPUT", "FAILED"},
    "PLANNING": {"EXECUTING", "NEEDS_INPUT", "FAILED"},
    "EXECUTING": {"EVALUATING", "FAILED"},
    "EVALUATING": {"LEARNING", "REVISING", "NEEDS_INPUT", "COMPLETED", "FAILED"},
    "LEARNING": {"OBSERVING", "COMPLETED", "NEEDS_INPUT", "FAILED"},
    "REVISING": {"HYPOTHESIZING", "PLANNING", "NEEDS_INPUT", "FAILED"},
    "NEEDS_INPUT": {"OBSERVING", "HYPOTHESIZING", "FAILED"},
    "COMPLETED": set(),
    "FAILED": set(),
}


class BrainStateError(ValueError):
    pass


class LearningEventSink(Protocol):
    def append(self, *, operation_id: str, event_type: str, occurred_at: str,
               actor: str, payload: dict[str, Any], event_id: str) -> dict: ...


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class BrainSession:
    """A small state controller; decisions are supplied by a trusted policy/model."""

    def __init__(self, objective: str, acceptance_criteria: list[str], *,
                 max_cycles: int = 5, actor: str = "brain:controller",
                 session_id: str | None = None,
                 event_sink: LearningEventSink | None = None) -> None:
        if not isinstance(objective, str) or not objective.strip():
            raise BrainStateError("objective must be non-blank")
        if (not isinstance(acceptance_criteria, list) or not acceptance_criteria
                or any(not isinstance(item, str) or not item.strip()
                       for item in acceptance_criteria)):
            raise BrainStateError("acceptance_criteria must be a non-empty string array")
        if isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or max_cycles < 1:
            raise BrainStateError("max_cycles must be a positive integer")
        if not isinstance(actor, str) or not actor.strip():
            raise BrainStateError("actor must be non-blank")
        self.session_id = session_id or "brain:" + uuid.uuid4().hex
        self.objective = objective
        self.acceptance_criteria = list(acceptance_criteria)
        self.max_cycles = max_cycles
        self.actor = actor
        self.event_sink = event_sink
        self.state = "CREATED"
        self.revision = 0
        self.cycles = 0
        self.history: list[dict[str, Any]] = []

    def snapshot(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id, "objective": self.objective,
            "acceptance_criteria": list(self.acceptance_criteria),
            "state": self.state, "revision": self.revision,
            "cycles": self.cycles, "max_cycles": self.max_cycles,
            "history": copy.deepcopy(self.history),
        }

    def transition(self, target: str, *, reason: str,
                   evidence_refs: list[str] | None = None,
                   decision_ref: str | None = None,
                   expected_revision: int | None = None) -> dict[str, Any]:
        if expected_revision is not None and expected_revision != self.revision:
            raise BrainStateError(
                f"revision conflict: expected {expected_revision}, current {self.revision}"
            )
        if not isinstance(target, str) or target not in STATES:
            raise BrainStateError(f"unknown cognitive state: {target}")
        if target not in TRANSITIONS[self.state]:
            raise BrainStateError(f"illegal transition: {self.state} -> {target}")
        if not isinstance(reason, str) or not reason.strip():
            raise BrainStateError("transition reason must be non-blank")
        if evidence_refs is not None and not isinstance(evidence_refs, list):
            raise BrainStateError("evidence_refs must be an array")
        refs = [] if evidence_refs is None else list(evidence_refs)
        if any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            raise BrainStateError("evidence_refs must contain non-blank strings")
        if decision_ref is not None and (not isinstance(decision_ref, str) or not decision_ref.strip()):
            raise BrainStateError("decision_ref must be null or a non-blank string")
        next_cycles = self.cycles + (1 if target == "EXECUTING" else 0)
        if next_cycles > self.max_cycles:
            raise BrainStateError("maximum cognitive execution cycles exceeded")

        event = {
            "session_id": self.session_id, "revision": self.revision + 1,
            "from_state": self.state, "to_state": target,
            "reason": reason, "evidence_refs": refs,
            "decision_ref": decision_ref, "cycle": next_cycles,
            "occurred_at": _now(),
        }
        # Append before mutating in-memory state: a failed ledger write must not
        # advance the session without a corresponding durable event.
        if self.event_sink is not None:
            self.event_sink.append(
                operation_id=f"{self.session_id}:transition:{self.revision + 1}",
                event_type="BRAIN_STATE_TRANSITION",
                occurred_at=event["occurred_at"], actor=self.actor,
                payload=copy.deepcopy(event),
                event_id="event:" + uuid.uuid4().hex,
            )
        self.state = target
        self.revision += 1
        self.cycles = next_cycles
        self.history.append(event)
        return copy.deepcopy(event)
