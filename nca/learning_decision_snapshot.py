"""Immutable, content-addressed inputs for a learning decision session.

The snapshot stores canonical JSON as immutable bytes. Persistence uses the
append-only learning ledger; this module does not implement cycle recovery.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any



def persist_decision_session_snapshot(
    *,
    snapshot: DecisionSessionSnapshot,
    event_ledger: AppendOnlyLearningLedger,
    actor: str,
) -> dict:
    """Persist the immutable session input as the first durable session record.

    Repeating the same snapshot is idempotent. Reusing a session ID with any
    changed input or component version is rejected.
    """
    from datetime import datetime, timezone

    from nca.learning_event_ledger import AppendOnlyLearningLedger, LearningLedgerError

    if not isinstance(snapshot, DecisionSessionSnapshot):
        raise DecisionSessionSnapshotError("snapshot must be DecisionSessionSnapshot")
    snapshot.validate()
    if not isinstance(event_ledger, AppendOnlyLearningLedger):
        raise DecisionSessionSnapshotError("event_ledger must be AppendOnlyLearningLedger")
    _validate_identity("actor", actor)
    payload = snapshot.to_event_payload()
    operation_id = f"learning-decision-session:{snapshot.session_id}"
    event_id = f"learning-decision-session-created:{snapshot.session_id}"
    existing = next(
        (item for item in event_ledger.read_events()
         if item["operation_id"] == operation_id),
        None,
    )
    if existing is not None:
        if (
            existing["event_id"] != event_id
            or existing["event_type"] != "DECISION_SESSION_CREATED"
            or existing["actor"] != actor
            or existing["payload"] != payload
        ):
            raise DecisionSessionSnapshotError(
                "session_id already exists with a different immutable snapshot"
            )
        return {"event": existing, "idempotent_replay": True}

    occurred_at = datetime.now(timezone.utc).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")
    try:
        event = event_ledger.append(
            operation_id=operation_id,
            event_id=event_id,
            event_type="DECISION_SESSION_CREATED",
            occurred_at=occurred_at,
            actor=actor,
            payload=payload,
        )
    except LearningLedgerError as exc:
        raise DecisionSessionSnapshotError(str(exc)) from exc
    return {"event": event, "idempotent_replay": False}


def load_decision_session_snapshot(
    *,
    session_id: str,
    event_ledger: AppendOnlyLearningLedger,
) -> DecisionSessionSnapshot:
    """Rebuild and verify a session snapshot from its immutable ledger event."""
    from nca.learning_event_ledger import AppendOnlyLearningLedger

    _validate_identity("session_id", session_id)
    if not isinstance(event_ledger, AppendOnlyLearningLedger):
        raise DecisionSessionSnapshotError("event_ledger must be AppendOnlyLearningLedger")
    operation_id = f"learning-decision-session:{session_id}"
    matches = [
        item for item in event_ledger.read_events()
        if item["operation_id"] == operation_id
    ]
    if len(matches) != 1:
        raise DecisionSessionSnapshotError(
            "session must have exactly one DECISION_SESSION_CREATED event"
        )
    event = matches[0]
    payload = event["payload"]
    if event["event_type"] != "DECISION_SESSION_CREATED" or not isinstance(payload, dict):
        raise DecisionSessionSnapshotError("session creation event has an invalid type or payload")
    if set(payload) != {
        "schema_version", "session_id", "task_id", "input_digest",
        "inputs", "component_versions",
    }:
        raise DecisionSessionSnapshotError("session creation payload has an invalid schema")
    if payload["session_id"] != session_id or payload["schema_version"] != 1:
        raise DecisionSessionSnapshotError("session creation identity or schema mismatch")
    snapshot = DecisionSessionSnapshot.create(
        session_id=session_id,
        task_id=payload["task_id"],
        inputs=payload["inputs"],
        component_versions=payload["component_versions"],
    )
    if snapshot.input_digest != payload["input_digest"]:
        raise DecisionSessionSnapshotError("persisted session snapshot digest mismatch")
    return snapshot
