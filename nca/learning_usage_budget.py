"""Immutable multi-dimensional usage reservations for external learning actions."""
from __future__ import annotations

from dataclasses import dataclass

from nca.learning_provider_protocol import UsageMeasure, LearningProviderProtocolError


class LearningUsageBudgetError(ValueError):
    pass


@dataclass(frozen=True)
class UsageLimit:
    metric: str
    unit: str
    maximum: int

    def validate(self) -> None:
        if not isinstance(self.metric, str) or not self.metric.strip():
            raise LearningUsageBudgetError("limit metric must be non-empty")
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise LearningUsageBudgetError("limit unit must be non-empty")
        if type(self.maximum) is not int or self.maximum < 0:
            raise LearningUsageBudgetError("limit maximum must be a non-negative integer")


@dataclass(frozen=True)
class UsageReservation:
    operation_id: str
    maximum_usage: tuple[UsageMeasure, ...]
    state: str = "RESERVED"
    actual_usage: tuple[UsageMeasure, ...] = ()

    def validate(self) -> None:
        if not isinstance(self.operation_id, str) or not self.operation_id.strip():
            raise LearningUsageBudgetError("operation_id must be non-empty")
        if self.state not in {"RESERVED", "UNKNOWN", "SETTLED"}:
            raise LearningUsageBudgetError("unsupported reservation state")
        _validate_usage(self.maximum_usage, "maximum_usage")
        if self.actual_usage:
            _validate_usage(self.actual_usage, "actual_usage")
        if self.state != "SETTLED" and self.actual_usage:
            raise LearningUsageBudgetError("only settled reservations may contain actual usage")


@dataclass(frozen=True)
class LearningUsageBudgetLedger:
    limits: tuple[UsageLimit, ...]
    reservations: tuple[UsageReservation, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.limits, tuple) or not self.limits:
            raise LearningUsageBudgetError("limits must be a non-empty tuple")
        keys = set()
        for limit in self.limits:
            if not isinstance(limit, UsageLimit):
                raise LearningUsageBudgetError("limits must contain UsageLimit values")
            limit.validate()
            key = (limit.metric, limit.unit)
            if key in keys:
                raise LearningUsageBudgetError("usage limit metric/unit pairs must be unique")
            keys.add(key)
        operations = set()
        for reservation in self.reservations:
            if not isinstance(reservation, UsageReservation):
                raise LearningUsageBudgetError("reservations must contain UsageReservation values")
            reservation.validate()
            if reservation.operation_id in operations:
                raise LearningUsageBudgetError("operation IDs must be unique")
            operations.add(reservation.operation_id)

    def remaining(self) -> dict[tuple[str, str], int]:
        totals = {(item.metric, item.unit): 0 for item in self.limits}
        for reservation in self.reservations:
            measures = reservation.actual_usage if reservation.state == "SETTLED" else reservation.maximum_usage
            for item in measures:
                key = (item.metric, item.unit)
                if key not in totals:
                    raise LearningUsageBudgetError(f"usage measure has no configured limit: {key}")
                totals[key] += item.amount
        return {
            key: limit.maximum - totals[key]
            for key, limit in (
                ((item.metric, item.unit), item) for item in self.limits
            )
        }

    def exceeded(self) -> dict[tuple[str, str], int]:
        remaining = self.remaining()
        return {key: -amount for key, amount in remaining.items() if amount < 0}

    def reserve(self, *, operation_id: str, maximum_usage: tuple[UsageMeasure, ...]) -> "LearningUsageBudgetLedger":
        if any(item.operation_id == operation_id for item in self.reservations):
            raise LearningUsageBudgetError("operation_id already has a usage reservation")
        _validate_usage(maximum_usage, "maximum_usage")
        available = self.remaining()
        for item in maximum_usage:
            key = (item.metric, item.unit)
            if key not in available or item.amount > available[key]:
                raise LearningUsageBudgetError(f"usage reservation exceeds remaining budget for {key}")
        reservation = UsageReservation(operation_id, maximum_usage)
        return LearningUsageBudgetLedger(self.limits, self.reservations + (reservation,))

    def mark_unknown(self, *, operation_id: str) -> "LearningUsageBudgetLedger":
        return self._replace_state(operation_id, "UNKNOWN", ())

    def settle(
        self, *, operation_id: str, actual_usage: tuple[UsageMeasure, ...],
    ) -> "LearningUsageBudgetLedger":
        _validate_usage(actual_usage, "actual_usage")
        return self._replace_state(operation_id, "SETTLED", actual_usage)

    def _replace_state(self, operation_id: str, state: str,
                       actual_usage: tuple[UsageMeasure, ...]) -> "LearningUsageBudgetLedger":
        matches = [item for item in self.reservations if item.operation_id == operation_id]
        if len(matches) != 1:
            raise LearningUsageBudgetError("operation_id must identify exactly one reservation")
        current = matches[0]
        if current.state == "SETTLED":
            raise LearningUsageBudgetError("settled usage reservation is immutable")
        if state == "UNKNOWN" and current.state != "RESERVED":
            raise LearningUsageBudgetError("only RESERVED usage can become UNKNOWN")
        if state == "SETTLED" and current.state not in {"RESERVED", "UNKNOWN"}:
            raise LearningUsageBudgetError("only RESERVED or UNKNOWN usage can be settled")
        allowed = {(item.metric, item.unit) for item in current.maximum_usage}
        actual = {(item.metric, item.unit) for item in actual_usage}
        if state == "SETTLED" and actual != allowed:
            raise LearningUsageBudgetError("actual usage must report every reserved metric/unit pair")
        updated = UsageReservation(operation_id, current.maximum_usage, state, actual_usage)
        rows = tuple(updated if item.operation_id == operation_id else item for item in self.reservations)
        return LearningUsageBudgetLedger(self.limits, rows)


def _validate_usage(values: tuple[UsageMeasure, ...], field: str) -> None:
    if not isinstance(values, tuple) or not values:
        raise LearningUsageBudgetError(f"{field} must be a non-empty tuple")
    keys = set()
    for item in values:
        if not isinstance(item, UsageMeasure):
            raise LearningUsageBudgetError(f"{field} must contain UsageMeasure values")
        try:
            item.validate()
        except LearningProviderProtocolError as exc:
            raise LearningUsageBudgetError(str(exc)) from exc
        key = (item.metric, item.unit)
        if key in keys:
            raise LearningUsageBudgetError(f"{field} contains duplicate metric/unit pairs")
        keys.add(key)
