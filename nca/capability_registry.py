"""In-memory, thread-safe Capability Registry reference implementation.

This registry is deliberately process-local. It validates and indexes immutable
manifest versions; it is not a durable distributed registry or trust authority.
"""
from __future__ import annotations

import hashlib
import json
import threading
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Iterable

from nca.capability_contract import validate_manifest


STATUSES = {"DRAFT", "QUALIFIED", "ACTIVE", "DEPRECATED", "DISABLED"}
TRANSITIONS = {
    "DRAFT": {"QUALIFIED", "DISABLED"},
    "QUALIFIED": {"ACTIVE", "DISABLED"},
    "ACTIVE": {"DEPRECATED", "DISABLED"},
    "DEPRECATED": {"DISABLED"},
    "DISABLED": set(),
}


class CapabilityRegistryError(ValueError):
    """Base error for registry operations."""


class CapabilityVersionConflict(CapabilityRegistryError):
    """Same capability/version was registered with different manifest content."""


class InvalidCapabilityTransition(CapabilityRegistryError):
    """Requested lifecycle transition is not permitted."""


class CapabilityNotFound(CapabilityRegistryError):
    """Requested capability version does not exist."""


@dataclass(frozen=True)
class RegistryEvent:
    sequence: int
    event_type: str
    capability_id: str
    version: str
    manifest_digest: str
    previous_status: str | None
    status: str
    reason: str


@dataclass(frozen=True)
class RegisteredCapability:
    manifest: dict[str, Any]
    manifest_digest: str
    status: str


def _manifest_digest(manifest: dict[str, Any]) -> str:
    # Deterministic Python reference encoding only; not RFC 8785/JCS.
    encoded = json.dumps(
        manifest, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


class InMemoryCapabilityRegistry:
    """Fast process-local registry with explicit version lifecycle.

    All mutations are protected by an RLock. Returned manifests/events are
    detached copies so callers cannot mutate registry state through references.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._entries: dict[tuple[str, str], RegisteredCapability] = {}
        self._events: list[RegistryEvent] = []

    def register(self, manifest: dict[str, Any], *, initial_status: str = "DRAFT",
                 reason: str = "manifest registered") -> RegisteredCapability:
        validate_manifest(manifest)
        if initial_status != "DRAFT":
            raise InvalidCapabilityTransition("registration must begin in DRAFT")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise CapabilityRegistryError("reason must be non-blank and at most 500 characters")

        stored = deepcopy(manifest)
        key = (stored["capability_id"], stored["version"])
        digest = _manifest_digest(stored)
        with self._lock:
            existing = self._entries.get(key)
            if existing is not None:
                if existing.manifest_digest != digest:
                    raise CapabilityVersionConflict(
                        f"{key[0]}@{key[1]} already exists with different manifest content"
                    )
                return RegisteredCapability(deepcopy(existing.manifest),
                                            existing.manifest_digest, existing.status)

            entry = RegisteredCapability(stored, digest, "DRAFT")
            self._entries[key] = entry
            self._append_event("REGISTERED", key, digest, None, "DRAFT", reason)
            return RegisteredCapability(deepcopy(stored), digest, "DRAFT")

    def transition(self, capability_id: str, version: str, new_status: str, *,
                   reason: str) -> RegisteredCapability:
        if new_status not in STATUSES:
            raise InvalidCapabilityTransition(f"unknown status: {new_status!r}")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise CapabilityRegistryError("reason must be non-blank and at most 500 characters")
        key = (capability_id, version)
        with self._lock:
            current = self._entries.get(key)
            if current is None:
                raise CapabilityNotFound(f"{capability_id}@{version} is not registered")
            if new_status == current.status:
                return RegisteredCapability(deepcopy(current.manifest),
                                            current.manifest_digest, current.status)
            if new_status not in TRANSITIONS[current.status]:
                raise InvalidCapabilityTransition(
                    f"transition {current.status} -> {new_status} is not allowed"
                )
            updated = RegisteredCapability(
                current.manifest, current.manifest_digest, new_status
            )
            self._entries[key] = updated
            self._append_event("STATUS_CHANGED", key, current.manifest_digest,
                               current.status, new_status, reason)
            return RegisteredCapability(deepcopy(updated.manifest),
                                        updated.manifest_digest, updated.status)

    def get(self, capability_id: str, version: str) -> RegisteredCapability:
        with self._lock:
            entry = self._entries.get((capability_id, version))
            if entry is None:
                raise CapabilityNotFound(f"{capability_id}@{version} is not registered")
            return RegisteredCapability(deepcopy(entry.manifest),
                                        entry.manifest_digest, entry.status)

    def list(self, *, capability_id: str | None = None,
             statuses: Iterable[str] | None = None) -> list[RegisteredCapability]:
        selected_statuses = set(statuses) if statuses is not None else None
        if selected_statuses is not None and not selected_statuses <= STATUSES:
            raise CapabilityRegistryError("statuses contains an unknown lifecycle status")
        with self._lock:
            rows = [
                RegisteredCapability(deepcopy(entry.manifest),
                                     entry.manifest_digest, entry.status)
                for (entry_id, _), entry in self._entries.items()
                if (capability_id is None or entry_id == capability_id)
                and (selected_statuses is None or entry.status in selected_statuses)
            ]
        return sorted(rows, key=lambda row: (
            row.manifest["capability_id"], row.manifest["version"]
        ))

    def events(self, *, after_sequence: int = 0) -> list[RegistryEvent]:
        if isinstance(after_sequence, bool) or not isinstance(after_sequence, int) or after_sequence < 0:
            raise CapabilityRegistryError("after_sequence must be a non-negative integer")
        with self._lock:
            return [event for event in self._events if event.sequence > after_sequence]

    def _append_event(self, event_type: str, key: tuple[str, str],
                      digest: str, previous: str | None, status: str,
                      reason: str) -> None:
        self._events.append(RegistryEvent(
            sequence=len(self._events) + 1,
            event_type=event_type,
            capability_id=key[0],
            version=key[1],
            manifest_digest=digest,
            previous_status=previous,
            status=status,
            reason=reason,
        ))
