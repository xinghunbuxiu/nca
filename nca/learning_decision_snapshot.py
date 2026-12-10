"""Immutable, content-addressed inputs for a learning decision session.

The snapshot stores canonical JSON as immutable bytes. Persistence uses the
append-only learning ledger; this module does not implement cycle recovery.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from nca.learning_event_ledger import AppendOnlyLearningLedger, LearningLedgerError


class DecisionSessionSnapshotError(ValueError):
    """Raised when a decision-session snapshot is invalid or corrupted."""


_REQUIRED_INPUT_FIELDS = frozenset({
    "criteria", "initial_assessments", "initial_evidence_lineage",
    "targets", "gap_requirements", "actions", "available_permissions",
    "budget", "budget_unit", "max_actions", "claim_proposals",
})


def _canonical_json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise DecisionSessionSnapshotError(
            f"snapshot value must be finite canonical JSON data: {exc}"
        ) from exc


def _validate_identity(field: str, value: Any) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise DecisionSessionSnapshotError(
            f"{field} must be a non-empty bounded string"
        )


@dataclass(frozen=True)
class DecisionSessionSnapshot:
    session_id: str
    task_id: str
    schema_version: int
    input_bytes: bytes
    component_versions_bytes: bytes
    input_digest: str

    @classmethod
    def create(
        cls, *, session_id: str, task_id: str,
        inputs: dict[str, Any], component_versions: dict[str, str],
    ) -> "DecisionSessionSnapshot":
        _validate_identity("session_id", session_id)
        _validate_identity("task_id", task_id)
        if not isinstance(inputs, dict):
            raise DecisionSessionSnapshotError("inputs must be an object")
        missing = _REQUIRED_INPUT_FIELDS - inputs.keys()
        extra = inputs.keys() - _REQUIRED_INPUT_FIELDS
        if missing:
            raise DecisionSessionSnapshotError(
                "inputs missing required fields: " + ", ".join(sorted(missing))
            )
        if extra:
            raise DecisionSessionSnapshotError(
                "inputs contain unsupported fields: " + ", ".join(sorted(extra))
            )
        if not isinstance(component_versions, dict) or not component_versions:
            raise DecisionSessionSnapshotError(
                "component_versions must be a non-empty object"
            )
        for name, version in component_versions.items():
            _validate_identity("component name", name)
            _validate_identity(f"version for {name}", version)

        input_bytes = _canonical_json_bytes(inputs)
        versions_bytes = _canonical_json_bytes(component_versions)
        digest_input = _canonical_json_bytes({
            "schema_version": 1, "session_id": session_id, "task_id": task_id,
            "inputs": json.loads(input_bytes),
            "component_versions": json.loads(versions_bytes),
        })
        digest = "sha256:" + hashlib.sha256(digest_input).hexdigest()
        return cls(session_id, task_id, 1, input_bytes, versions_bytes, digest)

    def validate(self) -> None:
        _validate_identity("session_id", self.session_id)
        _validate_identity("task_id", self.task_id)
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise DecisionSessionSnapshotError("unsupported snapshot schema version")
        if not isinstance(self.input_bytes, bytes) or not isinstance(
            self.component_versions_bytes, bytes
        ):
            raise DecisionSessionSnapshotError("snapshot payloads must be immutable bytes")
        try:
            inputs = json.loads(self.input_bytes.decode("utf-8"))
            versions = json.loads(self.component_versions_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DecisionSessionSnapshotError("snapshot bytes are invalid JSON") from exc
        if not isinstance(inputs, dict) or set(inputs) != _REQUIRED_INPUT_FIELDS:
            raise DecisionSessionSnapshotError("snapshot input fields do not match schema")
        if not isinstance(versions, dict) or not versions:
            raise DecisionSessionSnapshotError("component versions are invalid")
        for name, version in versions.items():
            _validate_identity("component name", name)
            _validate_identity(f"version for {name}", version)
        if _canonical_json_bytes(inputs) != self.input_bytes:
            raise DecisionSessionSnapshotError("input bytes are not canonical JSON")
        if _canonical_json_bytes(versions) != self.component_versions_bytes:
            raise DecisionSessionSnapshotError("component version bytes are not canonical JSON")
        expected = self.create(
            session_id=self.session_id, task_id=self.task_id,
            inputs=inputs, component_versions=versions,
        )
        if expected.input_digest != self.input_digest:
            raise DecisionSessionSnapshotError("snapshot digest mismatch")

    def inputs(self) -> dict[str, Any]:
        self.validate()
        return json.loads(self.input_bytes.decode("utf-8"))

    def component_versions(self) -> dict[str, str]:
        self.validate()
        return json.loads(self.component_versions_bytes.decode("utf-8"))

    def to_event_payload(self) -> dict[str, Any]:
        self.validate()
        return {
            "schema_version": self.schema_version,
            "session_id": self.session_id,
            "task_id": self.task_id,
            "input_digest": self.input_digest,
            "inputs": self.inputs(),
            "component_versions": self.component_versions(),
        }


def persist_decision_session_snapshot(
    *, snapshot: DecisionSessionSnapshot,
    event_ledger: AppendOnlyLearningLedger, actor: str,
) -> dict:
    """Persist the immutable session input as the first durable session record."""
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
         if item["operation_id"] == operation_id), None,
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
            operation_id=operation_id, event_id=event_id,
            event_type="DECISION_SESSION_CREATED", occurred_at=occurred_at,
            actor=actor, payload=payload,
        )
    except LearningLedgerError as exc:
        raise DecisionSessionSnapshotError(str(exc)) from exc
    return {"event": event, "idempotent_replay": False}


def load_decision_session_snapshot(
    *, session_id: str, event_ledger: AppendOnlyLearningLedger,
) -> DecisionSessionSnapshot:
    """Rebuild and verify a session snapshot from its immutable ledger event."""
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
        raise DecisionSessionSnapshotError(
            "session creation event has an invalid type or payload"
        )
    if set(payload) != {
        "schema_version", "session_id", "task_id", "input_digest",
        "inputs", "component_versions",
    }:
        raise DecisionSessionSnapshotError("session creation payload has an invalid schema")
    if payload["session_id"] != session_id or payload["schema_version"] != 1:
        raise DecisionSessionSnapshotError("session creation identity or schema mismatch")
    snapshot = DecisionSessionSnapshot.create(
        session_id=session_id, task_id=payload["task_id"],
        inputs=payload["inputs"], component_versions=payload["component_versions"],
    )
    if snapshot.input_digest != payload["input_digest"]:
        raise DecisionSessionSnapshotError("persisted session snapshot digest mismatch")
    return snapshot
