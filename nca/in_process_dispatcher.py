"""Safe in-process execution for explicitly registered NCA capabilities.

Manifest entrypoints are descriptive metadata only: this dispatcher never imports
or evaluates them. Handlers are injected by trusted application code.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
import traceback
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Protocol

from nca.capability_registry import CapabilityNotFound, InMemoryCapabilityRegistry
from nca.execution_trace import validate_execution_envelope


class DispatcherError(RuntimeError):
    """Base dispatcher error."""


class HandlerAlreadyRegistered(DispatcherError):
    pass


class HandlerNotFound(DispatcherError):
    pass


class InactiveCapability(DispatcherError):
    pass


class ObjectStore(Protocol):
    def put(self, payload: bytes) -> str: ...
    def get(self, digest: str) -> bytes: ...


class InMemoryContentStore:
    """Ephemeral content-addressed adapter for tests and single-process demos."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._objects: dict[str, bytes] = {}

    def put(self, payload: bytes) -> str:
        digest = "sha256:" + hashlib.sha256(payload).hexdigest()
        with self._lock:
            existing = self._objects.get(digest)
            if existing is not None and existing != payload:
                raise DispatcherError("content digest collision")
            self._objects[digest] = bytes(payload)
        return digest

    def get(self, digest: str) -> bytes:
        with self._lock:
            try:
                payload = self._objects[digest]
            except KeyError as exc:
                raise DispatcherError(f"object not found: {digest}") from exc
        if "sha256:" + hashlib.sha256(payload).hexdigest() != digest:
            raise DispatcherError("stored object digest mismatch")
        return bytes(payload)


@dataclass(frozen=True)
class ExecutionResult:
    envelope: dict[str, Any]
    output: dict[str, Any] | None
    error: str | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _canonical_json(value: Any) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise DispatcherError(f"payload must be JSON-compatible: {exc}") from exc


def _digest(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


class InProcessDispatcher:
    """Version-pinned, thread-safe dispatcher; no dynamic imports or network hops."""

    def __init__(self, registry: InMemoryCapabilityRegistry, *,
                 object_store: ObjectStore | None = None,
                 worker_id: str = "worker:in-process",
                 timeout_advisory: bool = True) -> None:
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be non-blank")
        self.registry = registry
        self.object_store = object_store or InMemoryContentStore()
        self.worker_id = worker_id
        self.timeout_advisory = timeout_advisory
        self._lock = threading.RLock()
        self._handlers: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {}
        self._semaphores: dict[tuple[str, str], threading.BoundedSemaphore] = {}

    def register_handler(self, capability_id: str, version: str,
                         handler: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        if not callable(handler):
            raise TypeError("handler must be callable")
        self.registry.get(capability_id, version)
        key = (capability_id, version)
        with self._lock:
            if key in self._handlers:
                raise HandlerAlreadyRegistered(f"handler already registered: {capability_id}@{version}")
            self._handlers[key] = handler

    def invoke(self, capability_id: str, version: str, payload: dict[str, Any], *,
               trace_id: str | None = None, parent_execution_id: str | None = None,
               workflow_id: str | None = None, config: dict[str, Any] | None = None,
               timeout_ms: int | None = None) -> ExecutionResult:
        if not isinstance(payload, dict):
            raise DispatcherError("capability input must be a JSON object")
        input_bytes = _canonical_json(payload)
        config_value = {} if config is None else config
        if not isinstance(config_value, dict):
            raise DispatcherError("config must be a JSON object")
        config_bytes = _canonical_json(config_value)
        registered = self.registry.get(capability_id, version)
        if registered.status != "ACTIVE":
            raise InactiveCapability(f"{capability_id}@{version} status is {registered.status}")
        key = (capability_id, version)
        with self._lock:
            handler = self._handlers.get(key)
            if handler is None:
                raise HandlerNotFound(f"no explicit handler for {capability_id}@{version}")
            limit = registered.manifest.get("resources", {}).get("max_parallelism", 1)
            semaphore = self._semaphores.setdefault(key, threading.BoundedSemaphore(limit))

        execution_id = "exec:" + uuid.uuid4().hex
        trace_id = trace_id or "trace:" + uuid.uuid4().hex
        created_at = _now()
        input_digest = self.object_store.put(input_bytes)
        input_ref = {"object_id": "cas:" + input_digest, "digest": input_digest,
                     "schema_ref": registered.manifest["inputs"]["schema_ref"],
                     "size_bytes": len(input_bytes)}
        envelope = {
            "schema": "NCA-EXECUTION-ENVELOPE", "schema_version": "0.1.0",
            "execution_id": execution_id, "trace_id": trace_id,
            "capability_id": capability_id, "capability_version": version,
            "contract_version": registered.manifest["contract_version"],
            "worker_id": self.worker_id, "attempt": 1, "status": "RUNNING",
            "created_at": created_at, "started_at": _now(),
            "input_refs": [input_ref], "output_refs": [], "event_refs": [],
            "config_digest": _digest(config_bytes),
        }
        if parent_execution_id is not None:
            envelope["parent_execution_id"] = parent_execution_id
        if workflow_id is not None:
            envelope["workflow_id"] = workflow_id
        validate_execution_envelope(envelope)

        started = time.perf_counter()
        output = None
        error_text = None
        acquired = semaphore.acquire()
        try:
            if not acquired:
                raise DispatcherError("capability concurrency slot unavailable")
            output = handler(json.loads(input_bytes))
            if not isinstance(output, dict):
                raise DispatcherError("capability handler must return a JSON object")
            output_bytes = _canonical_json(output)
            output_digest = self.object_store.put(output_bytes)
            envelope["output_refs"] = [{
                "object_id": "cas:" + output_digest, "digest": output_digest,
                "schema_ref": registered.manifest["outputs"]["schema_ref"],
                "size_bytes": len(output_bytes),
            }]
            envelope["status"] = "SUCCEEDED"
        except Exception as exc:  # preserve failure as a validated terminal envelope
            error_text = f"{type(exc).__name__}: {exc}"
            envelope["status"] = "FAILED"
            envelope["error"] = {
                "code": "HANDLER_FAILED" if not isinstance(exc, DispatcherError) else "DISPATCH_FAILED",
                "message": error_text[:2000], "retryable": False,
            }
            # Keep a bounded diagnostic digest, never a raw traceback in the envelope.
            envelope["metrics"] = {"output_bytes": len(traceback.format_exc().encode("utf-8"))}
        finally:
            if acquired:
                semaphore.release()
            elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
            envelope["finished_at"] = _now()
            metrics = envelope.setdefault("metrics", {})
            metrics["wall_time_ms"] = elapsed_ms
            metrics["input_bytes"] = len(input_bytes)
            if output is not None and envelope["status"] == "SUCCEEDED":
                metrics["output_bytes"] = len(_canonical_json(output))
        if timeout_ms is not None and (isinstance(timeout_ms, bool) or not isinstance(timeout_ms, int) or timeout_ms <= 0):
            raise ValueError("timeout_ms must be a positive integer")
        if timeout_ms is not None and elapsed_ms > timeout_ms and self.timeout_advisory:
            envelope.setdefault("metrics", {})["timeout_advisory_exceeded_ms"] = elapsed_ms - timeout_ms
        validate_execution_envelope(envelope)
        return ExecutionResult(envelope=envelope, output=output if error_text is None else None,
                               error=error_text)

    def get_object(self, digest: str) -> bytes:
        return self.object_store.get(digest)
