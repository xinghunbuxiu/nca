"""Append a complete bounded decision-cycle report to the learning event ledger.

The event is an auditable snapshot, not a resumable execution checkpoint.
The underlying JSONL ledger remains single-writer and local-reference only.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import fields, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from nca.learning_event_ledger import AppendOnlyLearningLedger, LearningLedgerError
from nca.learning_decision_cycle import LearningDecisionEvent
from nca.learning_decision_snapshot import (
    DecisionSessionSnapshotError, load_decision_session_snapshot,
)

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


class LearningDecisionPersistenceError(ValueError):
    pass


def _json_value(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return {item.name: _json_value(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, Enum):
        return _json_value(value.value)
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise LearningDecisionPersistenceError("report dictionaries must use string keys")
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise LearningDecisionPersistenceError("report contains a non-finite number")
        return value
    raise LearningDecisionPersistenceError(
        f"report contains unsupported value type: {type(value).__name__}"
    )


def persist_learning_decision_report(
    *,
    session_id: str,
    report: Any,
    event_ledger: AppendOnlyLearningLedger,
    actor: str,
) -> dict:
    """Persist one report idempotently; changed content under a session ID is rejected."""
    for name, value in (("session_id", session_id), ("actor", actor)):
        if not isinstance(value, str) or not _SAFE_ID.fullmatch(value):
            raise LearningDecisionPersistenceError(f"{name} must be a safe record identifier")
    if not isinstance(event_ledger, AppendOnlyLearningLedger):
        raise LearningDecisionPersistenceError("event_ledger must be AppendOnlyLearningLedger")
    required = (
        "task_id", "initial_diagnosis", "final_diagnosis", "iterations",
        "events", "planned_budget", "actual_cost", "stop_reason",
        "cost_entries", "automatic_knowledge_acceptance",
    )
    if any(not hasattr(report, name) for name in required):
        raise LearningDecisionPersistenceError("report is not a complete learning decision-cycle report")
    if type(report.planned_budget) is not int or report.planned_budget < 0:
        raise LearningDecisionPersistenceError("planned_budget must be a non-negative integer")
    if type(report.actual_cost) is not int or report.actual_cost < 0:
        raise LearningDecisionPersistenceError("actual_cost must be a non-negative integer")
    if not isinstance(report.cost_entries, tuple):
        raise LearningDecisionPersistenceError("cost_entries must be a tuple")
    cost_total = 0
    cost_units = set()
    for entry in report.cost_entries:
        if not is_dataclass(entry) or not hasattr(entry, "validate"):
            raise LearningDecisionPersistenceError("every cost entry must be a validated cost record")
        entry.validate()
        cost_total += entry.amount
        cost_units.add(entry.unit)
    if len(cost_units) > 1:
        raise LearningDecisionPersistenceError("report contains mixed cost units")
    if cost_total != report.actual_cost:
        raise LearningDecisionPersistenceError("actual_cost does not equal the sum of cost entries")

    report_payload = _json_value(report)
    payload = {
        "schema_version": 1,
        "session_id": session_id,
        "report": report_payload,
    }
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    digest = "sha256:" + hashlib.sha256(encoded).hexdigest()
    operation_id = f"learning-decision-cycle:{session_id}"
    event_id = f"learning-decision-cycle-event:{session_id}"
    existing = next(
        (item for item in event_ledger.read_events()
         if item["operation_id"] == operation_id),
        None,
    )
    if existing is not None:
        if (
            existing["event_id"] != event_id
            or existing["event_type"] != "LEARNING_DECISION_CYCLE_RECORDED"
            or existing["actor"] != actor
            or existing["payload"] != payload
        ):
            raise LearningDecisionPersistenceError(
                "session_id already exists with different decision-cycle content"
            )
        return {
            "session_id": session_id,
            "report_digest": digest,
            "ledger_event": existing,
            "idempotent_replay": True,
        }

    occurred_at = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    try:
        event = event_ledger.append(
            operation_id=operation_id,
            event_id=event_id,
            event_type="LEARNING_DECISION_CYCLE_RECORDED",
            occurred_at=occurred_at,
            actor=actor,
            payload=payload,
        )
    except LearningLedgerError as exc:
        raise LearningDecisionPersistenceError(str(exc)) from exc
    return {
        "session_id": session_id,
        "report_digest": digest,
        "ledger_event": event,
        "idempotent_replay": False,
    }



class LearningDecisionEventWriter:
    """Write decision events synchronously before the cycle advances."""
    def __init__(self, *, session_id: str, event_ledger: AppendOnlyLearningLedger,
                 actor: str):
        for name, value in (("session_id", session_id), ("actor", actor)):
            if not isinstance(value, str) or not _SAFE_ID.fullmatch(value):
                raise LearningDecisionPersistenceError(f"{name} must be a safe record identifier")
        if not isinstance(event_ledger, AppendOnlyLearningLedger):
            raise LearningDecisionPersistenceError("event_ledger must be AppendOnlyLearningLedger")
        self.session_id, self.event_ledger, self.actor = session_id, event_ledger, actor
        try:
            self._snapshot = load_decision_session_snapshot(
                session_id=session_id, event_ledger=event_ledger,
            )
        except DecisionSessionSnapshotError as exc:
            raise LearningDecisionPersistenceError(
                f"decision session snapshot must be persisted and valid before stage events: {exc}"
            ) from exc
        self._sequence = 0
        events = event_ledger.read_events()
        creation_index = next(
            (index for index, item in enumerate(events)
             if item["operation_id"] == f"learning-decision-session:{session_id}"),
            None,
        )
        prefix = f"learning-decision-event:{session_id}:"
        stage_indices = [index for index, item in enumerate(events)
                         if item["operation_id"].startswith(prefix)]
        if creation_index is None or any(index < creation_index for index in stage_indices):
            raise LearningDecisionPersistenceError(
                "session creation snapshot must precede all stage events"
            )
        if stage_indices:
            raise LearningDecisionPersistenceError(
                "session already has write-ahead events; inspect recovery state instead of replaying"
            )

    def __call__(self, event: LearningDecisionEvent) -> dict:
        if not isinstance(event, LearningDecisionEvent):
            raise LearningDecisionPersistenceError("event must be LearningDecisionEvent")
        if event.sequence != self._sequence + 1:
            raise LearningDecisionPersistenceError("decision event sequence must be contiguous")
        payload = {
            "schema_version": 1, "session_id": self.session_id,
            "input_digest": self._snapshot.input_digest,
            "sequence": event.sequence, "event_type": event.event_type,
            "action_id": event.action_id, "details": list(event.details),
        }
        occurred_at = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        stored = self.event_ledger.append(
            operation_id=f"learning-decision-event:{self.session_id}:{event.sequence}",
            event_id=f"learning-decision-event-id:{self.session_id}:{event.sequence}",
            event_type="LEARNING_DECISION_STAGE", occurred_at=occurred_at,
            actor=self.actor, payload=payload,
        )
        self._sequence = event.sequence
        return stored


def inspect_learning_decision_recovery(*, session_id: str,
                                       event_ledger: AppendOnlyLearningLedger) -> dict:
    """Validate a session event stream, then classify unfinished work.

    The ledger validates its global hash chain. This function additionally
    validates the session-local sequence, event envelope, event vocabulary,
    and per-action transition order. It never authorizes automatic replay.
    """
    if not isinstance(session_id, str) or not _SAFE_ID.fullmatch(session_id):
        raise LearningDecisionPersistenceError("session_id must be a safe record identifier")
    if not isinstance(event_ledger, AppendOnlyLearningLedger):
        raise LearningDecisionPersistenceError("event_ledger must be AppendOnlyLearningLedger")

    try:
        snapshot = load_decision_session_snapshot(
            session_id=session_id, event_ledger=event_ledger,
        )
    except DecisionSessionSnapshotError as exc:
        raise LearningDecisionPersistenceError(
            f"valid immutable session snapshot is required for recovery: {exc}"
        ) from exc

    all_events = event_ledger.read_events()
    creation_index = next(
        (index for index, item in enumerate(all_events)
         if item["operation_id"] == f"learning-decision-session:{session_id}"),
        None,
    )
    prefix = f"learning-decision-event:{session_id}:"
    indexed_stages = [
        (index, item) for index, item in enumerate(all_events)
        if item["operation_id"].startswith(prefix)
    ]
    if creation_index is None or any(index < creation_index for index, _ in indexed_stages):
        raise LearningDecisionPersistenceError(
            "session creation snapshot must precede all stage events"
        )
    stored = [item for _, item in indexed_stages]
    # Keep session events ordered by the ledger, then verify their local sequence.
    if False:
        stored = [
        item for item in event_ledger.read_events()
        if item["operation_id"].startswith(prefix)
    ]
    rows = []
    for item in stored:
        payload = item["payload"]
        if item["event_type"] != "LEARNING_DECISION_STAGE":
            raise LearningDecisionPersistenceError("session event has an unexpected ledger event type")
        if not isinstance(payload, dict) or set(payload) != {
            "schema_version", "session_id", "input_digest", "sequence", "event_type", "action_id", "details"
        }:
            raise LearningDecisionPersistenceError("session event payload has an invalid schema")
        if payload["schema_version"] != 1 or payload["session_id"] != session_id:
            raise LearningDecisionPersistenceError("session event identity or schema version mismatch")
        if payload["input_digest"] != snapshot.input_digest:
            raise LearningDecisionPersistenceError(
                "session event input_digest does not match immutable session snapshot"
            )
        sequence = payload["sequence"]
        if type(sequence) is not int or sequence < 1:
            raise LearningDecisionPersistenceError("session event sequence must be a positive integer")
        expected_operation = f"{prefix}{sequence}"
        expected_event_id = f"learning-decision-event-id:{session_id}:{sequence}"
        if item["operation_id"] != expected_operation or item["event_id"] != expected_event_id:
            raise LearningDecisionPersistenceError("session event identifiers do not match its sequence")
        if not isinstance(payload["details"], list) or any(
            not isinstance(detail, str) for detail in payload["details"]
        ):
            raise LearningDecisionPersistenceError("session event details must be a list of strings")
        rows.append(payload)

    rows.sort(key=lambda row: row["sequence"])
    for expected_sequence, row in enumerate(rows, start=1):
        if row["sequence"] != expected_sequence:
            raise LearningDecisionPersistenceError(
                f"session event sequence discontinuity: expected {expected_sequence}, got {row['sequence']}"
            )

    allowed_types = {
        "GAPS_DIAGNOSED", "QUESTIONS_GENERATED", "ACTION_SELECTED",
        "ACTION_EXECUTION_STARTED", "ACTION_EXECUTION_OBSERVED",
        "ACTION_REVIEWED", "EVIDENCE_REVIEWED", "GAPS_REASSESSED",
    }
    if rows and rows[0]["event_type"] != "GAPS_DIAGNOSED":
        raise LearningDecisionPersistenceError("session event stream must begin with GAPS_DIAGNOSED")

    phases = {}
    action_order = []
    for row in rows:
        event_type, action_id = row["event_type"], row["action_id"]
        if event_type not in allowed_types:
            raise LearningDecisionPersistenceError(f"unknown learning decision event type: {event_type}")
        if event_type in {"GAPS_DIAGNOSED", "QUESTIONS_GENERATED"}:
            if action_id is not None:
                raise LearningDecisionPersistenceError(f"{event_type} must not reference an action")
            continue
        if not isinstance(action_id, str) or not action_id.strip():
            raise LearningDecisionPersistenceError(f"{event_type} requires an action ID")

        phase = phases.get(action_id)
        if event_type == "ACTION_SELECTED":
            if phase is not None:
                raise LearningDecisionPersistenceError("action has duplicate or out-of-order selection events")
            phases[action_id] = "SELECTED"
            action_order.append(action_id)
        elif event_type == "ACTION_EXECUTION_STARTED":
            if phase != "SELECTED":
                raise LearningDecisionPersistenceError("execution start requires a prior unique action selection")
            phases[action_id] = "STARTED"
        elif event_type == "ACTION_EXECUTION_OBSERVED":
            if phase != "STARTED":
                raise LearningDecisionPersistenceError("execution observation requires a prior execution start")
            phases[action_id] = "OBSERVED"
        elif event_type == "ACTION_REVIEWED":
            if phase != "OBSERVED":
                raise LearningDecisionPersistenceError("action review requires a prior execution observation")
            if not any(detail.startswith("NEXT_STEP:") for detail in row["details"]):
                raise LearningDecisionPersistenceError("action review is missing its next-step decision")
            phases[action_id] = "REVIEWED"
        elif event_type == "EVIDENCE_REVIEWED":
            if phase != "REVIEWED":
                raise LearningDecisionPersistenceError("evidence review requires a prior action review")
            if not any(detail.startswith("NEXT_STEP:ASSESS_EVIDENCE") for detail in
                       next(item for item in rows
                            if item["event_type"] == "ACTION_REVIEWED"
                            and item["action_id"] == action_id)["details"]):
                raise LearningDecisionPersistenceError("evidence review was not authorized by action review")
            phases[action_id] = "EVIDENCE_REVIEWED"
        elif event_type == "GAPS_REASSESSED":
            if phase != "EVIDENCE_REVIEWED":
                raise LearningDecisionPersistenceError("gap reassessment requires a prior evidence review")
            phases[action_id] = "REASSESSED"

    statuses = []
    for action_id in action_order:
        phase = phases[action_id]
        if phase in {"SELECTED", "STARTED"}:
            status = "OUTCOME_UNKNOWN_REQUIRES_RECONCILIATION" if phase == "STARTED" else "ACTION_NOT_STARTED"
        elif phase == "OBSERVED":
            status = "ACTION_REVIEW_PENDING"
        elif phase == "REVIEWED":
            review = next(item for item in rows
                          if item["event_type"] == "ACTION_REVIEWED"
                          and item["action_id"] == action_id)
            if any(detail == "NEXT_STEP:ASSESS_EVIDENCE" for detail in review["details"]):
                status = "EVIDENCE_REVIEW_PENDING"
            else:
                status = "ACTION_REVIEWED_NO_PENDING_EVIDENCE"
        else:
            status = "ACTION_REVIEWED_NO_PENDING_EVIDENCE"
        statuses.append({"action_id": action_id, "status": status})

    return {
        "session_id": session_id,
        "event_count": len(rows),
        "actions": statuses,
        "automatic_replay_authorized": False,
    }
