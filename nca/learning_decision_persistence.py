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
