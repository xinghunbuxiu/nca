"""Durable event-sourced persistence for multi-dimensional learning budgets."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from nca.learning_event_ledger import AppendOnlyLearningLedger, LearningLedgerError
from nca.learning_provider_protocol import UsageMeasure
from nca.learning_usage_budget import LearningUsageBudgetError, LearningUsageBudgetLedger, UsageLimit


class LearningUsageBudgetPersistenceError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _serialize(values: tuple[UsageMeasure, ...]) -> list[dict]:
    return [{"metric": x.metric, "amount": x.amount, "unit": x.unit} for x in values]


def _deserialize(value, field: str) -> tuple[UsageMeasure, ...]:
    if not isinstance(value, list) or not value:
        raise LearningUsageBudgetPersistenceError(f"{field} must be a non-empty list")
    result = []
    for row in value:
        if not isinstance(row, dict) or set(row) != {"metric", "amount", "unit"}:
            raise LearningUsageBudgetPersistenceError(f"{field} contains an invalid measure")
        item = UsageMeasure(row["metric"], row["amount"], row["unit"])
        item.validate()
        result.append(item)
    if len({(x.metric, x.unit) for x in result}) != len(result):
        raise LearningUsageBudgetPersistenceError(f"{field} contains duplicate metric/unit pairs")
    return tuple(result)


@dataclass
class PersistentLearningUsageBudget:
    """Durable budget projection sharing the provider event ledger."""

    budget_id: str
    actor: str
    event_ledger: AppendOnlyLearningLedger
    projection: LearningUsageBudgetLedger

    @classmethod
    def open(cls, *, budget_id: str, actor: str, limits: Iterable[UsageLimit],
             event_ledger: AppendOnlyLearningLedger) -> "PersistentLearningUsageBudget":
        for name, value in (("budget_id", budget_id), ("actor", actor)):
            if not isinstance(value, str) or not value.strip():
                raise LearningUsageBudgetPersistenceError(f"{name} must be non-empty")
        if not isinstance(event_ledger, AppendOnlyLearningLedger):
            raise LearningUsageBudgetPersistenceError("event_ledger must be AppendOnlyLearningLedger")
        try:
            initial = LearningUsageBudgetLedger(tuple(limits))
        except LearningUsageBudgetError as exc:
            raise LearningUsageBudgetPersistenceError(str(exc)) from exc

        prefix = f"learning-usage-budget:{budget_id}:"
        events = [e for e in event_ledger.read_events()
                  if e["operation_id"].startswith(prefix)]
        if not events:
            payload = {
                "schema_version": 1, "budget_id": budget_id,
                "limits": [{"metric": x.metric, "unit": x.unit, "maximum": x.maximum}
                           for x in initial.limits],
            }
            cls._append(event_ledger, actor, f"{prefix}CONFIGURED",
                        f"learning-usage-budget-event:{budget_id}:CONFIGURED",
                        "LEARNING_USAGE_BUDGET_CONFIGURED", payload)
            return cls(budget_id, actor, event_ledger, initial)

        first = events[0]
        expected_limits = [{"metric": x.metric, "unit": x.unit, "maximum": x.maximum}
                           for x in initial.limits]
        if (first["operation_id"] != f"{prefix}CONFIGURED"
                or first["event_type"] != "LEARNING_USAGE_BUDGET_CONFIGURED"
                or first["payload"] != {"schema_version": 1, "budget_id": budget_id,
                                        "limits": expected_limits}):
            raise LearningUsageBudgetPersistenceError("persisted budget configuration mismatch")

        projection = initial
        seen = {first["operation_id"]}
        for event in events[1:]:
            payload = event["payload"]
            if (not isinstance(payload, dict) or payload.get("schema_version") != 1
                    or payload.get("budget_id") != budget_id):
                raise LearningUsageBudgetPersistenceError("budget event identity/schema mismatch")
            operation_id = payload.get("operation_id")
            if not isinstance(operation_id, str) or not operation_id.strip():
                raise LearningUsageBudgetPersistenceError("budget event requires operation_id")
            kind = event["event_type"]
            try:
                if kind == "LEARNING_USAGE_BUDGET_RESERVED":
                    expected = f"{prefix}{operation_id}:RESERVED"
                    if event["operation_id"] != expected:
                        raise LearningUsageBudgetPersistenceError("reservation event ID mismatch")
                    projection = projection.reserve(
                        operation_id=operation_id,
                        maximum_usage=_deserialize(payload.get("maximum_usage"), "maximum_usage"))
                elif kind == "LEARNING_USAGE_BUDGET_UNKNOWN":
                    if event["operation_id"] != f"{prefix}{operation_id}:UNKNOWN":
                        raise LearningUsageBudgetPersistenceError("unknown event ID mismatch")
                    projection = projection.mark_unknown(operation_id=operation_id)
                elif kind == "LEARNING_USAGE_BUDGET_SETTLED":
                    if event["operation_id"] != f"{prefix}{operation_id}:SETTLED":
                        raise LearningUsageBudgetPersistenceError("settlement event ID mismatch")
                    projection = projection.settle(
                        operation_id=operation_id,
                        actual_usage=_deserialize(payload.get("actual_usage"), "actual_usage"))
                else:
                    raise LearningUsageBudgetPersistenceError(f"unsupported budget event type: {kind}")
            except LearningUsageBudgetError as exc:
                raise LearningUsageBudgetPersistenceError(str(exc)) from exc
            if event["operation_id"] in seen:
                raise LearningUsageBudgetPersistenceError("duplicate budget event operation")
            seen.add(event["operation_id"])
        return cls(budget_id, actor, event_ledger, projection)

    @staticmethod
    def _append(ledger, actor, operation_id, event_id, event_type, payload):
        try:
            return ledger.append(operation_id=operation_id, event_id=event_id,
                                 event_type=event_type, occurred_at=_now(),
                                 actor=actor, payload=payload)
        except LearningLedgerError as exc:
            raise LearningUsageBudgetPersistenceError(str(exc)) from exc

    def _write(self, operation_id: str, state: str, values: tuple[UsageMeasure, ...] | None = None):
        payload = {"schema_version": 1, "budget_id": self.budget_id,
                   "operation_id": operation_id}
        if state == "RESERVED":
            payload["maximum_usage"] = _serialize(values)
        elif state == "SETTLED":
            payload["actual_usage"] = _serialize(values)
        prefix = f"learning-usage-budget:{self.budget_id}:{operation_id}:{state}"
        return self._append(
            self.event_ledger, self.actor, prefix,
            f"learning-usage-budget-event:{self.budget_id}:{operation_id}:{state}",
            f"LEARNING_USAGE_BUDGET_{state}", payload)

    def reserve(self, *, operation_id: str,
                maximum_usage: tuple[UsageMeasure, ...]) -> LearningUsageBudgetLedger:
        try:
            updated = self.projection.reserve(operation_id=operation_id,
                                              maximum_usage=maximum_usage)
        except LearningUsageBudgetError as exc:
            raise LearningUsageBudgetPersistenceError(str(exc)) from exc
        self._write(operation_id, "RESERVED", maximum_usage)
        self.projection = updated
        return updated

    def mark_unknown(self, *, operation_id: str) -> LearningUsageBudgetLedger:
        try:
            updated = self.projection.mark_unknown(operation_id=operation_id)
        except LearningUsageBudgetError as exc:
            raise LearningUsageBudgetPersistenceError(str(exc)) from exc
        self._write(operation_id, "UNKNOWN")
        self.projection = updated
        return updated

    def settle(self, *, operation_id: str,
               actual_usage: tuple[UsageMeasure, ...]) -> LearningUsageBudgetLedger:
        try:
            updated = self.projection.settle(operation_id=operation_id,
                                             actual_usage=actual_usage)
        except LearningUsageBudgetError as exc:
            raise LearningUsageBudgetPersistenceError(str(exc)) from exc
        self._write(operation_id, "SETTLED", actual_usage)
        self.projection = updated
        return updated

    def inspect(self) -> dict:
        return {"budget_id": self.budget_id, "remaining": self.projection.remaining(),
                "exceeded": self.projection.exceeded(),
                "reservations": self.projection.reservations,
                "durable": True, "distributed_atomicity": False}
