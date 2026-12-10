"""Durable lifecycle events for provider-backed learning actions.

The adapter is append-only and single-writer, matching the underlying local
learning ledger. It does not authenticate actors or coordinate distributed
workers. Unknown provider outcomes are never retried automatically.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from nca.knowledge_archive import KnowledgeArchive
from nca.learning_event_ledger import AppendOnlyLearningLedger, LearningLedgerError
from nca.learning_provider_protocol import (
    ExternalLearningActionReceipt, ExternalLearningActionRequest,
    LearningProviderProtocolError, ProviderCapabilities,
)


class ProviderLifecycleError(ValueError):
    pass


class ProviderOutcomeUnknown(ProviderLifecycleError):
    """Provider invocation may have caused an external effect; reconcile first."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class ProviderLifecycleEventWriter:
    ledger: AppendOnlyLearningLedger
    actor: str

    def __post_init__(self) -> None:
        if not isinstance(self.ledger, AppendOnlyLearningLedger):
            raise ProviderLifecycleError("ledger must be AppendOnlyLearningLedger")
        if not isinstance(self.actor, str) or not self.actor.strip():
            raise ProviderLifecycleError("actor must be non-empty")

    def append(self, *, operation_id: str, state: str, payload: dict) -> dict:
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ProviderLifecycleError("operation_id must be non-empty")
        if state not in {"STARTED", "SUCCEEDED", "FAILED", "UNKNOWN", "RECONCILED"}:
            raise ProviderLifecycleError("unsupported provider lifecycle state")
        if not isinstance(payload, dict):
            raise ProviderLifecycleError("payload must be an object")
        event_operation = f"provider-learning-action:{operation_id}:{state}"
        try:
            return self.ledger.append(
                operation_id=event_operation,
                event_id=f"provider-learning-action-event:{operation_id}:{state}",
                event_type=f"EXTERNAL_LEARNING_ACTION_{state}",
                occurred_at=_now(),
                actor=self.actor,
                payload={"operation_id": operation_id, **payload},
            )
        except LearningLedgerError as exc:
            raise ProviderLifecycleError(str(exc)) from exc

    def inspect(self, *, operation_id: str) -> dict:
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ProviderLifecycleError("operation_id must be non-empty")
        prefix = f"provider-learning-action:{operation_id}:"
        events = [
            event for event in self.ledger.read_events()
            if event["operation_id"].startswith(prefix)
        ]
        states = []
        expected = {
            "EXTERNAL_LEARNING_ACTION_STARTED": "STARTED",
            "EXTERNAL_LEARNING_ACTION_SUCCEEDED": "SUCCEEDED",
            "EXTERNAL_LEARNING_ACTION_FAILED": "FAILED",
            "EXTERNAL_LEARNING_ACTION_UNKNOWN": "UNKNOWN",
            "EXTERNAL_LEARNING_ACTION_RECONCILED": "RECONCILED",
        }
        for event in events:
            state = expected.get(event["event_type"])
            if state is None or event["payload"].get("operation_id") != operation_id:
                raise ProviderLifecycleError("provider lifecycle event identity or type is invalid")
            states.append((state, event["payload"]))
        if not states:
            return {"operation_id": operation_id, "state": "NOT_STARTED", "automatic_retry_authorized": False}
        if states[0][0] != "STARTED" or len(states) > 3:
            raise ProviderLifecycleError("provider lifecycle event ordering is invalid")
        start_payload = states[0][1]
        if len(states) == 1:
            return {"operation_id": operation_id, "state": "OUTCOME_UNKNOWN_REQUIRES_RECONCILIATION",
                    "automatic_retry_authorized": False}
        terminal, payload = states[1]
        if terminal not in {"SUCCEEDED", "FAILED", "UNKNOWN"}:
            raise ProviderLifecycleError("provider lifecycle terminal event is invalid")
        if payload.get("idempotency_key") != start_payload.get("idempotency_key"):
            raise ProviderLifecycleError("terminal idempotency key does not match start")
        if len(states) == 3:
            reconciliation_state, reconciliation = states[2]
            if terminal != "UNKNOWN" or reconciliation_state != "RECONCILED":
                raise ProviderLifecycleError("only UNKNOWN operations may receive a reconciliation event")
            if reconciliation.get("idempotency_key") != start_payload.get("idempotency_key"):
                raise ProviderLifecycleError("reconciliation idempotency key does not match start")
            payload = reconciliation
            terminal = "RECONCILED"
        return {
            "operation_id": operation_id,
            "state": terminal,
            "automatic_retry_authorized": False,
            "requires_reconciliation": terminal == "UNKNOWN",
            "terminal_payload": payload,
        }


def execute_provider_learning_action(
    *,
    request: ExternalLearningActionRequest,
    capabilities: ProviderCapabilities,
    invoke: Callable[[ExternalLearningActionRequest], ExternalLearningActionReceipt],
    archive: KnowledgeArchive,
    event_writer: ProviderLifecycleEventWriter,
) -> ExternalLearningActionReceipt:
    """Write STARTED before invoking provider; record terminal receipt or UNKNOWN.

    The provider adapter must archive exact raw request/response bytes before
    returning a successful receipt. Credentials must never be placed in the
    request object or event payload.
    """
    request.validate()
    capabilities.validate()
    if not callable(invoke):
        raise ProviderLifecycleError("invoke must be callable")
    if not isinstance(archive, KnowledgeArchive):
        raise ProviderLifecycleError("archive must be KnowledgeArchive")
    if not isinstance(event_writer, ProviderLifecycleEventWriter):
        raise ProviderLifecycleError("event_writer must be ProviderLifecycleEventWriter")

    prior = event_writer.inspect(operation_id=request.operation_id)
    if prior["state"] != "NOT_STARTED":
        raise ProviderLifecycleError("operation already exists; inspect and reconcile instead of replaying")

    event_writer.append(
        operation_id=request.operation_id,
        state="STARTED",
        payload={
            "idempotency_key": request.idempotency_key,
            "provider_id": request.provider_id,
            "provider_version": request.provider_version,
            "operation_kind": request.operation_kind,
            "request_digest": request.request_digest,
            "request_archive_digest": request.request_archive_digest,
        },
    )
    try:
        receipt = invoke(request)
        if not isinstance(receipt, ExternalLearningActionReceipt):
            raise ProviderLifecycleError("provider must return ExternalLearningActionReceipt")
        receipt_summary = receipt.validate_against(request, capabilities)
        if receipt.status == "SUCCEEDED":
            raw_response = archive.get_object(receipt.response_archive_digest)
            import hashlib
            actual_digest = "sha256:" + hashlib.sha256(raw_response).hexdigest()
            if actual_digest != receipt.response_archive_digest:
                raise ProviderLifecycleError("archived provider response digest mismatch")
        state = receipt.status
        event_writer.append(
            operation_id=request.operation_id,
            state=state,
            payload={
                "idempotency_key": request.idempotency_key,
                "provider_id": request.provider_id,
                "provider_version": request.provider_version,
                "provider_request_id": receipt.provider_request_id,
                "request_digest": request.request_digest,
                "response_archive_digest": receipt.response_archive_digest,
                "started_at": receipt.started_at,
                "finished_at": receipt.finished_at,
                "actual_usage": [
                    {"metric": item.metric, "amount": item.amount, "unit": item.unit}
                    for item in receipt.actual_usage
                ],
                "budget_overrun_by_unit": receipt_summary["budget_overrun_by_unit"],
                "requires_reconciliation": receipt_summary["requires_reconciliation"],
            },
        )
        if receipt.status == "UNKNOWN":
            raise ProviderOutcomeUnknown("provider returned UNKNOWN; reconcile before any retry")
        return receipt
    except ProviderOutcomeUnknown:
        raise
    except Exception as exc:
        # The invocation may have reached the provider even if local code failed.
        try:
            event_writer.append(
                operation_id=request.operation_id,
                state="UNKNOWN",
                payload={
                    "idempotency_key": request.idempotency_key,
                    "provider_id": request.provider_id,
                    "provider_version": request.provider_version,
                    "request_digest": request.request_digest,
                    "failure_type": type(exc).__name__,
                    "requires_reconciliation": True,
                },
            )
        except ProviderLifecycleError:
            # Preserve the original failure; a missing terminal event leaves STARTED,
            # which inspection still classifies as requiring reconciliation.
            pass
        raise ProviderOutcomeUnknown(
            "provider invocation did not produce a trusted receipt; reconcile before retry"
        ) from exc


def reconcile_provider_learning_action(
    *,
    operation_id: str,
    idempotency_key: str,
    provider_outcome: str,
    provider_request_id: str | None,
    reconciliation_reference: str,
    event_writer: ProviderLifecycleEventWriter,
) -> dict:
    """Record an externally confirmed outcome; this function does not authenticate it."""
    for name, value in (
        ("operation_id", operation_id), ("idempotency_key", idempotency_key),
        ("provider_outcome", provider_outcome), ("reconciliation_reference", reconciliation_reference),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ProviderLifecycleError(f"{name} must be non-empty")
    if provider_outcome not in {"SUCCEEDED", "FAILED", "ABORTED"}:
        raise ProviderLifecycleError("provider_outcome must be SUCCEEDED, FAILED, or ABORTED")
    current = event_writer.inspect(operation_id=operation_id)
    if current["state"] != "OUTCOME_UNKNOWN_REQUIRES_RECONCILIATION" and current["state"] != "UNKNOWN":
        raise ProviderLifecycleError("only an unresolved or UNKNOWN operation can be reconciled")
    event_writer.append(
        operation_id=operation_id,
        state="RECONCILED",
        payload={
            "idempotency_key": idempotency_key,
            "provider_outcome": provider_outcome,
            "provider_request_id": provider_request_id,
            "reconciliation_reference": reconciliation_reference,
        },
    )
    return event_writer.inspect(operation_id=operation_id)
