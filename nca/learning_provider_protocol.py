"""Provider-neutral contracts for auditable external learning actions.

This module defines validation and archival boundaries only. It does not call
providers, implement network retries, or claim production provider integration.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from nca.knowledge_archive import KnowledgeArchive


class LearningProviderProtocolError(ValueError):
    pass


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise LearningProviderProtocolError(f"{field} must be non-empty text")


def _digest(value: str, field: str) -> None:
    if (not isinstance(value, str) or not value.startswith("sha256:")
            or len(value) != 71
            or any(char not in "0123456789abcdef" for char in value[7:])):
        raise LearningProviderProtocolError(f"{field} must be a SHA-256 digest")


def _timestamp(value: str, field: str) -> datetime:
    _required(value, field)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise LearningProviderProtocolError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise LearningProviderProtocolError(f"{field} must include a timezone")
    return parsed


@dataclass(frozen=True)
class UsageMeasure:
    """One additive quantity; different units are never combined."""
    metric: str
    amount: int
    unit: str

    def validate(self) -> None:
        _required(self.metric, "usage metric")
        _required(self.unit, "usage unit")
        if type(self.amount) is not int or self.amount < 0:
            raise LearningProviderProtocolError("usage amount must be a non-negative integer")


@dataclass(frozen=True)
class ProviderCapabilities:
    provider_id: str
    provider_version: str
    supports_idempotency: bool
    supports_reconciliation: bool
    enforces_usage_caps: bool
    captures_raw_response: bool

    def validate(self) -> None:
        _required(self.provider_id, "provider_id")
        _required(self.provider_version, "provider_version")
        for field in (
            "supports_idempotency", "supports_reconciliation",
            "enforces_usage_caps", "captures_raw_response",
        ):
            if type(getattr(self, field)) is not bool:
                raise LearningProviderProtocolError(f"{field} must be boolean")


@dataclass(frozen=True)
class ArchivedProviderExchange:
    request_digest: str
    response_digest: str

    def validate(self) -> None:
        _digest(self.request_digest, "request_digest")
        _digest(self.response_digest, "response_digest")


def archive_provider_exchange(
    *,
    archive: KnowledgeArchive,
    credential_free_request: bool,
    request_bytes: bytes,
    raw_response_bytes: bytes,
) -> ArchivedProviderExchange:
    """Archive exact request/response bytes; credentials must be removed first.

    The boolean is an explicit caller assertion, not an automatic secret
    scanner. Provider credentials must be injected out-of-band by adapters.
    """
    if not isinstance(archive, KnowledgeArchive):
        raise LearningProviderProtocolError("archive must be KnowledgeArchive")
    if credential_free_request is not True:
        raise LearningProviderProtocolError("request must be reviewed as credential-free before archival")
    if not isinstance(request_bytes, bytes) or not request_bytes:
        raise LearningProviderProtocolError("request_bytes must be non-empty bytes")
    if not isinstance(raw_response_bytes, bytes) or not raw_response_bytes:
        raise LearningProviderProtocolError("raw_response_bytes must be non-empty bytes")
    request_digest = archive.put_object(request_bytes)
    response_digest = archive.put_object(raw_response_bytes)
    result = ArchivedProviderExchange(request_digest, response_digest)
    result.validate()
    return result


@dataclass(frozen=True)
class ExternalLearningActionRequest:
    operation_id: str
    idempotency_key: str
    provider_id: str
    provider_version: str
    operation_kind: str
    required_permission: str
    request_digest: str
    request_archive_digest: str
    maximum_billable_usage: tuple[UsageMeasure, ...]
    created_at: str

    def validate(self) -> None:
        for field in (
            "operation_id", "idempotency_key", "provider_id",
            "provider_version", "operation_kind", "required_permission",
        ):
            _required(getattr(self, field), field)
        _digest(self.request_digest, "request_digest")
        _digest(self.request_archive_digest, "request_archive_digest")
        if self.request_digest != self.request_archive_digest:
            raise LearningProviderProtocolError("request digest must identify the archived exact request bytes")
        _timestamp(self.created_at, "created_at")
        _validate_measures(self.maximum_billable_usage, "maximum_billable_usage")


@dataclass(frozen=True)
class ExternalLearningActionReceipt:
    operation_id: str
    idempotency_key: str
    provider_id: str
    provider_version: str
    request_digest: str
    status: str
    started_at: str
    finished_at: str
    actual_usage: tuple[UsageMeasure, ...]
    response_archive_digest: str | None = None
    provider_request_id: str | None = None

    def validate_against(
        self,
        request: ExternalLearningActionRequest,
        capabilities: ProviderCapabilities,
    ) -> dict:
        request.validate()
        capabilities.validate()
        for field in ("operation_id", "idempotency_key", "provider_id", "provider_version"):
            if getattr(self, field) != getattr(request, field):
                raise LearningProviderProtocolError(f"receipt {field} does not match request")
        if self.request_digest != request.request_digest:
            raise LearningProviderProtocolError("receipt request digest does not match request")
        if capabilities.provider_id != request.provider_id or capabilities.provider_version != request.provider_version:
            raise LearningProviderProtocolError("provider capabilities do not match request provider")
        if self.status not in {"SUCCEEDED", "FAILED", "UNKNOWN"}:
            raise LearningProviderProtocolError("receipt status is unsupported")
        started = _timestamp(self.started_at, "started_at")
        finished = _timestamp(self.finished_at, "finished_at")
        if finished < started:
            raise LearningProviderProtocolError("finished_at precedes started_at")
        if self.status == "UNKNOWN":
            if not isinstance(self.actual_usage, tuple):
                raise LearningProviderProtocolError("unknown receipt actual_usage must be a tuple")
            if self.actual_usage:
                _validate_measures(self.actual_usage, "actual_usage")
        else:
            _validate_measures(self.actual_usage, "actual_usage")
        if self.response_archive_digest is not None:
            _digest(self.response_archive_digest, "response_archive_digest")
        if self.status == "SUCCEEDED" and self.response_archive_digest is None:
            raise LearningProviderProtocolError("successful receipt requires an archived raw response")
        if self.status == "UNKNOWN" and self.response_archive_digest is not None:
            raise LearningProviderProtocolError("unknown receipt cannot assert a completed response artifact")
        if self.provider_request_id is not None:
            _required(self.provider_request_id, "provider_request_id")
        if self.status != "UNKNOWN":
            expected = {(item.metric, item.unit) for item in request.maximum_billable_usage}
            actual = {(item.metric, item.unit) for item in self.actual_usage}
            if actual != expected:
                raise LearningProviderProtocolError("actual usage must report every and only declared billable metric")
        maximum = _aggregate_by_unit(request.maximum_billable_usage)
        actual = _aggregate_by_unit(self.actual_usage)
        exceeded = {
            unit: amount for unit, amount in actual.items()
            if amount > maximum.get(unit, 0)
        }
        return {
            "status": self.status,
            "budget_overrun_by_unit": exceeded,
            "automatic_retry_authorized": False,
            "requires_reconciliation": self.status == "UNKNOWN",
        }


def authorize_external_learning_action(
    *,
    request: ExternalLearningActionRequest,
    capabilities: ProviderCapabilities,
    available_permissions: Iterable[str],
    remaining_budget_by_measure: dict[tuple[str, str], int],
) -> dict:
    """Preflight each metric/unit pair independently; never mix unlike measures."""

    request.validate()
    capabilities.validate()
    if capabilities.provider_id != request.provider_id or capabilities.provider_version != request.provider_version:
        raise LearningProviderProtocolError("provider capabilities do not match request provider")
    permissions = set()
    for permission in available_permissions:
        _required(permission, "available permission")
        if permission in permissions:
            raise LearningProviderProtocolError("available permissions must be unique")
        permissions.add(permission)
    if request.required_permission not in permissions:
        raise LearningProviderProtocolError("required provider permission is not granted")
    required_capabilities = (
        capabilities.supports_idempotency,
        capabilities.supports_reconciliation,
        capabilities.enforces_usage_caps,
        capabilities.captures_raw_response,
    )
    if not all(required_capabilities):
        raise LearningProviderProtocolError(
            "provider lacks mandatory idempotency, reconciliation, usage-cap, or raw-response guarantees"
        )
    if not isinstance(remaining_budget_by_measure, dict):
        raise LearningProviderProtocolError("remaining_budget_by_measure must be an object")
    for key, amount in remaining_budget_by_measure.items():
        if (not isinstance(key, tuple) or len(key) != 2
                or any(not isinstance(part, str) or not part.strip() for part in key)):
            raise LearningProviderProtocolError("budget keys must be (metric, unit) pairs")
        if type(amount) is not int or amount < 0:
            raise LearningProviderProtocolError("remaining budget values must be non-negative integers")
    required = {(item.metric, item.unit): item.amount for item in request.maximum_billable_usage}
    for measure, amount in required.items():
        if measure not in remaining_budget_by_measure or amount > remaining_budget_by_measure[measure]:
            raise LearningProviderProtocolError(
                f"maximum billable usage exceeds remaining budget for {measure[0]} [{measure[1]}]"
            )
    return {
        "authorized": True,
        "operation_id": request.operation_id,
        "idempotency_key": request.idempotency_key,
        "maximum_billable_usage_by_measure": [
            {"metric": metric, "unit": unit, "amount": amount}
            for (metric, unit), amount in sorted(required.items())
        ],
    }


def _validate_measures(values: tuple[UsageMeasure, ...], field: str) -> None:
    if not isinstance(values, tuple) or not values:
        raise LearningProviderProtocolError(f"{field} must be a non-empty tuple")
    keys = set()
    for item in values:
        if not isinstance(item, UsageMeasure):
            raise LearningProviderProtocolError(f"{field} must contain UsageMeasure values")
        item.validate()
        key = (item.metric, item.unit)
        if key in keys:
            raise LearningProviderProtocolError(f"{field} contains duplicate metric/unit pairs")
        keys.add(key)


def _aggregate_by_unit(values: tuple[UsageMeasure, ...]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for item in values:
        totals[item.unit] = totals.get(item.unit, 0) + item.amount
    return totals
