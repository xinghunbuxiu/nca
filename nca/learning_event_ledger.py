"""Append-only learning-event ledger reference adapter.

This is a single-writer local reference implementation, not a distributed
coordinator. The event chain detects mutation/reordering but does not prove
actor identity, trusted time, or event authenticity.
"""
from __future__ import annotations
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

GENESIS = "sha256:" + "0" * 64
LEDGER_SCHEMA = "NCA-LEARNING-EVENT"
LEDGER_VERSION = "1.0.0"


class LearningLedgerError(ValueError):
    pass


def canonical_event_bytes(event: dict, *, omit_digest: bool = False) -> bytes:
    value = dict(event)
    if omit_digest:
        value.pop("event_digest", None)
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise LearningLedgerError(f"event is not canonical JSON: {exc}") from exc


def event_digest(event: dict) -> str:
    return "sha256:" + hashlib.sha256(
        canonical_event_bytes(event, omit_digest=True)
    ).hexdigest()


def seal_event(event: dict) -> dict:
    result = dict(event)
    result.pop("event_digest", None)
    result["event_digest"] = event_digest(result)
    return result


def validate_event(event: Any, *, expected_sequence: int,
                   expected_previous: str) -> dict:
    if not isinstance(event, dict):
        raise LearningLedgerError("event must be an object")
    required = {
        "schema", "schema_version", "event_id", "operation_id", "sequence",
        "previous_event_digest", "event_type", "occurred_at", "actor",
        "payload", "event_digest",
    }
    if set(event) != required:
        raise LearningLedgerError("event fields do not match the required envelope")
    if event["schema"] != LEDGER_SCHEMA or event["schema_version"] != LEDGER_VERSION:
        raise LearningLedgerError("unsupported event schema/version")
    for key in ("event_id", "operation_id", "event_type", "occurred_at", "actor"):
        value = event[key]
        if not isinstance(value, str) or not value.strip() or len(value) > 500:
            raise LearningLedgerError(f"{key} must be a non-empty bounded string")
    if isinstance(event["sequence"], bool) or not isinstance(event["sequence"], int):
        raise LearningLedgerError("sequence must be an integer")
    if event["sequence"] != expected_sequence:
        raise LearningLedgerError(
            f"sequence discontinuity: expected {expected_sequence}, got {event['sequence']}"
        )
    if event["previous_event_digest"] != expected_previous:
        raise LearningLedgerError("previous event digest does not match ledger head")
    timestamp = event["occurred_at"]
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise LearningLedgerError("occurred_at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise LearningLedgerError("occurred_at must include a timezone offset")
    if not isinstance(event["payload"], dict):
        raise LearningLedgerError("payload must be an object")
    expected = event_digest(event)
    if event["event_digest"] != expected:
        raise LearningLedgerError("event digest mismatch")
    return event


def validate_event_chain(events: list[dict]) -> dict:
    previous = GENESIS
    operations = {}
    event_ids = set()
    for index, event in enumerate(events, start=1):
        validate_event(event, expected_sequence=index, expected_previous=previous)
        operation = event["operation_id"]
        if operation in operations:
            raise LearningLedgerError(f"duplicate operation_id: {operation}")
        if event["event_id"] in event_ids:
            raise LearningLedgerError(f"duplicate event_id: {event['event_id']}")
        operations[operation] = event["event_digest"]
        event_ids.add(event["event_id"])
        previous = event["event_digest"]
    return {
        "event_count": len(events),
        "head_sequence": len(events),
        "head_digest": previous,
        "operation_count": len(operations),
    }


class AppendOnlyLearningLedger:
    """Single-writer JSONL reference ledger; not safe for concurrent writers."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.touch(mode=0o600)

    def read_events(self) -> list[dict]:
        raw = self.path.read_bytes()
        if raw and not raw.endswith(b"\n"):
            raise LearningLedgerError("ledger has an incomplete trailing event")
        events = []
        for line_number, line in enumerate(raw.splitlines(), start=1):
            try:
                def pairs_hook(pairs):
                    result = {}
                    for key, value in pairs:
                        if key in result:
                            raise LearningLedgerError(f"duplicate JSON key: {key}")
                        result[key] = value
                    return result
                def reject_constant(value):
                    raise LearningLedgerError(f"non-finite JSON value: {value}")
                event = json.loads(line.decode("utf-8"), object_pairs_hook=pairs_hook,
                                   parse_constant=reject_constant)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise LearningLedgerError(
                    f"invalid event JSON on line {line_number}"
                ) from exc
            events.append(event)
        validate_event_chain(events)
        return events

    def head(self) -> dict:
        events = self.read_events()
        if not events:
            return {"sequence": 0, "event_digest": GENESIS}
        last = events[-1]
        return {"sequence": last["sequence"], "event_digest": last["event_digest"]}

    def append(self, *, operation_id: str, event_type: str, occurred_at: str,
               actor: str, payload: dict, event_id: str) -> dict:
        # Read/validate before writing. This adapter deliberately assumes one writer.
        events = self.read_events()
        for existing in events:
            if existing["operation_id"] == operation_id:
                candidate = {
                    "operation_id": operation_id, "event_type": event_type,
                    "occurred_at": occurred_at, "actor": actor, "payload": payload,
                }
                prior = {key: existing[key] for key in candidate}
                if canonical_event_bytes(prior) != canonical_event_bytes(candidate):
                    raise LearningLedgerError(
                        f"idempotency conflict for operation_id: {operation_id}"
                    )
                return existing
        previous = events[-1]["event_digest"] if events else GENESIS
        event = seal_event({
            "schema": LEDGER_SCHEMA,
            "schema_version": LEDGER_VERSION,
            "event_id": event_id,
            "operation_id": operation_id,
            "sequence": len(events) + 1,
            "previous_event_digest": previous,
            "event_type": event_type,
            "occurred_at": occurred_at,
            "actor": actor,
            "payload": payload,
        })
        validate_event(event, expected_sequence=len(events) + 1,
                       expected_previous=previous)
        line = canonical_event_bytes(event) + b"\n"
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND)
        try:
            written = os.write(fd, line)
            if written != len(line):
                raise LearningLedgerError("short write; ledger requires recovery review")
            os.fsync(fd)
        finally:
            os.close(fd)
        return event
