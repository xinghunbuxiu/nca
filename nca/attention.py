"""Finite-capacity attention selection from measurable signal properties.

This is a deliberately small experimental mechanism. It does not understand
semantic importance; it allocates a limited budget using signal magnitude and
change magnitude supplied by the experiment.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class AttentionSignal:
    signal_id: str
    modality: str
    magnitude: float
    change_magnitude: float
    cost: float = 1.0


@dataclass(frozen=True)
class AttendedSignal:
    signal_id: str
    modality: str
    priority: float
    cost: float


@dataclass(frozen=True)
class AttentionResult:
    capacity: float
    used_capacity: float
    attended: tuple[AttendedSignal, ...]
    unattended_signal_ids: tuple[str, ...]


class AttentionSelector:
    """Greedy finite-budget selector; no semantic or emotion labels involved."""

    def __init__(self, *, magnitude_weight: float = 0.5,
                 change_weight: float = 0.5) -> None:
        for name, value in (("magnitude_weight", magnitude_weight),
                            ("change_weight", change_weight)):
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        if magnitude_weight + change_weight <= 0:
            raise ValueError("at least one attention weight must be positive")
        total = magnitude_weight + change_weight
        self.magnitude_weight = magnitude_weight / total
        self.change_weight = change_weight / total

    @staticmethod
    def _unit_interval(value: float, name: str) -> None:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"{name} must be numeric")
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"{name} must be between 0 and 1")

    def select(self, signals: Iterable[AttentionSignal], *,
               capacity: float) -> AttentionResult:
        if not isinstance(capacity, (int, float)) or isinstance(capacity, bool):
            raise ValueError("capacity must be numeric")
        if not math.isfinite(capacity) or capacity < 0:
            raise ValueError("capacity must be finite and non-negative")
        items = tuple(signals)
        seen: set[str] = set()
        for item in items:
            if not isinstance(item, AttentionSignal):
                raise TypeError("signals must contain AttentionSignal values")
            if not isinstance(item.signal_id, str) or not item.signal_id.strip():
                raise ValueError("signal_id must be non-empty")
            if item.signal_id in seen:
                raise ValueError("signal_id values must be unique")
            seen.add(item.signal_id)
            if not isinstance(item.modality, str) or not item.modality.strip():
                raise ValueError("modality must be non-empty")
            self._unit_interval(item.magnitude, "magnitude")
            self._unit_interval(item.change_magnitude, "change_magnitude")
            if (not isinstance(item.cost, (int, float)) or isinstance(item.cost, bool)
                    or not math.isfinite(item.cost) or item.cost <= 0):
                raise ValueError("cost must be finite and positive")

        ranked = []
        for item in items:
            priority = (self.magnitude_weight * item.magnitude
                        + self.change_weight * item.change_magnitude)
            ranked.append((-(priority / item.cost), -priority, item.signal_id, item, priority))
        ranked.sort(key=lambda row: row[:3])

        selected: list[AttendedSignal] = []
        selected_ids: set[str] = set()
        used = 0.0
        for _, _, _, item, priority in ranked:
            if used + item.cost <= capacity + 1e-12:
                selected.append(AttendedSignal(item.signal_id, item.modality, priority, float(item.cost)))
                selected_ids.add(item.signal_id)
                used += item.cost

        # Return selection in the original input order for stable event recording.
        by_id = {item.signal_id: item for item in selected}
        ordered = tuple(by_id[item.signal_id] for item in items if item.signal_id in by_id)
        unattended = tuple(item.signal_id for item in items if item.signal_id not in selected_ids)
        return AttentionResult(float(capacity), used, ordered, unattended)
