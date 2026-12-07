"""Strict, dependency-free validation for NCA Execution Envelope v0.1.

An envelope records trace metadata and immutable object references. It never
embeds large payloads and does not itself provide a trusted clock or ledger.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

SCHEMA_ID = "NCA-EXECUTION-ENVELOPE"
SCHEMA_VERSION = "0.1.0"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
CAPABILITY_ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*$")
SEMVER_RE = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
)
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
TERMINAL = {"SUCCEEDED", "FAILED", "CANCELLED", "REJECTED", "TIMED_OUT"}
STATUSES = {"QUEUED", "RUNNING"} | TERMINAL
TOP_REQUIRED = {
    "schema", "schema_version", "execution_id", "trace_id", "capability_id",
    "capability_version", "contract_version", "status", "created_at",
    "input_refs", "output_refs", "event_refs", "config_digest",
}
TOP_ALLOWED = TOP_REQUIRED | {
    "worker_id", "workflow_id", "parent_execution_id", "attempt",
    "started_at", "finished_at", "error", "metrics",
}


class ExecutionEnvelopeError(ValueError):
    """Raised when an execution envelope violates the v0.1 contract."""


def _fail(path: str, message: str) -> None:
    raise ExecutionEnvelopeError(f"{path}: {message}")


def _object(value: Any, path: str, required: set[str], allowed: set[str]) -> dict:
    if not isinstance(value, dict):
        _fail(path, "must be an object")
    if any(not isinstance(key, str) for key in value):
        _fail(path, "object keys must be strings")
    missing = required - value.keys()
    extra = value.keys() - allowed
    if missing:
        _fail(path, f"missing fields: {', '.join(sorted(missing))}")
    if extra:
        _fail(path, f"unknown fields: {', '.join(sorted(extra))}")
    return value


def _string(value: Any, path: str, *, maximum: int = 500) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        _fail(path, f"must be a non-blank string of at most {maximum} characters")


def _identifier(value: Any, path: str) -> None:
    if not isinstance(value, str) or not ID_RE.fullmatch(value):
        _fail(path, "invalid identifier")


def _timestamp(value: Any, path: str) -> datetime:
    _string(value, path, maximum=100)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        _fail(path, "must be an ISO-8601 date-time")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        _fail(path, "must include a timezone offset")
    return parsed


def _digest(value: Any, path: str) -> None:
    if not isinstance(value, str) or not DIGEST_RE.fullmatch(value):
        _fail(path, "must be sha256:<64 lowercase hex characters>")


def _nonnegative_integer(value: Any, path: str, *, minimum: int = 0) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        _fail(path, f"must be an integer >= {minimum}")


def _object_refs(value: Any, path: str) -> None:
    if not isinstance(value, list):
        _fail(path, "must be an array")
    if len(value) > 100_000:
        _fail(path, "must contain at most 100000 references")
    seen = set()
    for index, item in enumerate(value):
        ref_path = f"{path}[{index}]"
        ref = _object(item, ref_path, {"object_id", "digest", "schema_ref"},
                      {"object_id", "digest", "schema_ref", "size_bytes"})
        _string(ref["object_id"], ref_path + ".object_id")
        _digest(ref["digest"], ref_path + ".digest")
        _string(ref["schema_ref"], ref_path + ".schema_ref")
        if "size_bytes" in ref:
            _nonnegative_integer(ref["size_bytes"], ref_path + ".size_bytes")
        identity = (ref["object_id"], ref["digest"], ref["schema_ref"])
        if identity in seen:
            _fail(path, "duplicate object reference")
        seen.add(identity)


def _event_refs(value: Any, path: str) -> None:
    if not isinstance(value, list):
        _fail(path, "must be an array")
    if len(value) > 100_000:
        _fail(path, "must contain at most 100000 references")
    seen = set()
    for index, item in enumerate(value):
        ref_path = f"{path}[{index}]"
        ref = _object(item, ref_path, {"event_id", "event_digest"},
                      {"event_id", "event_digest"})
        _identifier(ref["event_id"], ref_path + ".event_id")
        _digest(ref["event_digest"], ref_path + ".event_digest")
        if ref["event_id"] in seen:
            _fail(path, "duplicate event reference")
        seen.add(ref["event_id"])


def validate_execution_envelope(value: Any) -> dict:
    """Validate and return an envelope without mutating it."""
    row = _object(value, "envelope", TOP_REQUIRED, TOP_ALLOWED)
    if row["schema"] != SCHEMA_ID:
        _fail("schema", "unsupported schema identifier")
    if row["schema_version"] != SCHEMA_VERSION:
        _fail("schema_version", f"unsupported version: {row['schema_version']!r}")

    for field in ("execution_id", "trace_id"):
        _identifier(row[field], field)
    if (not isinstance(row["capability_id"], str) or len(row["capability_id"]) > 120
            or not CAPABILITY_ID_RE.fullmatch(row["capability_id"])):
        _fail("capability_id", "invalid capability identifier")
    for field in ("capability_version", "contract_version"):
        if not isinstance(row[field], str) or not SEMVER_RE.fullmatch(row[field]):
            _fail(field, "must be a semantic version")
    for field in ("worker_id", "workflow_id", "parent_execution_id"):
        if field in row:
            _identifier(row[field], field)
    if row.get("parent_execution_id") == row["execution_id"]:
        _fail("parent_execution_id", "execution cannot be its own parent")
    if "attempt" in row:
        _nonnegative_integer(row["attempt"], "attempt", minimum=1)
        if row["attempt"] > 1_000_000:
            _fail("attempt", "must be <= 1000000")

    status = row["status"]
    if not isinstance(status, str) or status not in STATUSES:
        _fail("status", f"must be one of {', '.join(sorted(STATUSES))}")

    created = _timestamp(row["created_at"], "created_at")
    started = _timestamp(row["started_at"], "started_at") if "started_at" in row else None
    finished = _timestamp(row["finished_at"], "finished_at") if "finished_at" in row else None
    if started is not None and started < created:
        _fail("started_at", "cannot precede created_at")
    if finished is not None and started is not None and finished < started:
        _fail("finished_at", "cannot precede started_at")

    if status == "QUEUED" and (started is not None or finished is not None):
        _fail("status", "QUEUED execution cannot have started_at or finished_at")
    if status == "RUNNING" and (started is None or finished is not None):
        _fail("status", "RUNNING execution requires started_at and forbids finished_at")
    if status in TERMINAL and finished is None:
        _fail("finished_at", "terminal execution requires finished_at")

    _object_refs(row["input_refs"], "input_refs")
    _object_refs(row["output_refs"], "output_refs")
    _event_refs(row["event_refs"], "event_refs")
    _digest(row["config_digest"], "config_digest")

    if "error" in row:
        error = _object(row["error"], "error", {"code", "message", "retryable"},
                        {"code", "message", "retryable"})
        if not isinstance(error["code"], str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}", error["code"]):
            _fail("error.code", "invalid error code")
        _string(error["message"], "error.message", maximum=2000)
        if not isinstance(error["retryable"], bool):
            _fail("error.retryable", "must be a boolean")
        if status not in {"FAILED", "CANCELLED", "REJECTED", "TIMED_OUT"}:
            _fail("error", "error details are only valid for failed, cancelled, rejected, or timed-out executions")
    if status in {"FAILED", "REJECTED", "TIMED_OUT"} and "error" not in row:
        _fail("error", f"{status} execution requires structured error details")

    if "metrics" in row:
        metrics = _object(row["metrics"], "metrics", set(), {
            "wall_time_ms", "cpu_time_ms", "queue_wait_ms",
            "peak_memory_bytes", "input_bytes", "output_bytes",
        })
        for key, metric in metrics.items():
            _nonnegative_integer(metric, "metrics." + key)

    return row



def loads_execution_envelope(data: str | bytes) -> dict:
    """Parse strict JSON and validate an execution envelope."""
    def pairs_no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ExecutionEnvelopeError(f"duplicate object key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ExecutionEnvelopeError(f"non-finite JSON number is forbidden: {value}")

    try:
        parsed = json.loads(data, object_pairs_hook=pairs_no_duplicates,
                            parse_constant=reject_constant)
    except ExecutionEnvelopeError:
        raise
    except (TypeError, ValueError, UnicodeDecodeError) as exc:
        raise ExecutionEnvelopeError(f"invalid JSON: {exc}") from exc
    return validate_execution_envelope(parsed)
