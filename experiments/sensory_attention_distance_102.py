"""Compare continuous-distance grouping with discretized sector grouping.

All locations and thresholds are synthetic model coordinates. This is a
representation experiment, not a claim about biological receptive fields.
"""
from __future__ import annotations

import json
from math import cos, pi, sin, sqrt
from typing import Iterable

from nca.sensory_signal_bridge import SensorySignalObservation
from nca.sensory_attention import sensory_signal_id


ANGLES_DEGREES = (0.0, 20.0, 44.0, 179.0, -179.0)
DISTANCE_THRESHOLDS = (0.1, 0.4, 0.5, 1.0)


def observations(rotation_degrees: float = 0.0):
    return tuple(
        SensorySignalObservation(
            source_tick=1,
            modality="mechanical_receptor",
            channel="continuous-distance-probe",
            location=(
                cos((angle + rotation_degrees) * pi / 180.0),
                sin((angle + rotation_degrees) * pi / 180.0),
            ),
            activation=strength,
            change_magnitude=strength,
        )
        for angle, strength in zip(ANGLES_DEGREES, (0.9, 0.3, 0.2, 0.8, 0.1))
    )


def _distance(left, right) -> float:
    return sqrt(sum((a - b) ** 2 for a, b in zip(left.location, right.location)))


def continuous_components(
    signals: Iterable[SensorySignalObservation], *, distance_threshold: float
) -> tuple[tuple[SensorySignalObservation, ...], ...]:
    if isinstance(distance_threshold, bool) or not isinstance(distance_threshold, (int, float)):
        raise ValueError("distance_threshold must be numeric")
    if not 0.0 <= distance_threshold:
        raise ValueError("distance_threshold must be non-negative")
    items = tuple(signals)
    if len({sensory_signal_id(item) for item in items}) != len(items):
        raise ValueError("signal identities must be unique")

    remaining = set(range(len(items)))
    components = []
    while remaining:
        seed = min(remaining)
        component = {seed}
        frontier = [seed]
        while frontier:
            current = frontier.pop()
            neighbors = {
                candidate for candidate in remaining - component
                if _distance(items[current], items[candidate]) <= distance_threshold
            }
            component.update(neighbors)
            frontier.extend(sorted(neighbors))
        remaining -= component
        components.append(tuple(items[index] for index in sorted(component)))
    return tuple(components)


def select_distance_groups(
    signals: Iterable[SensorySignalObservation], *, distance_threshold: float,
    capacity: int
) -> tuple[tuple[SensorySignalObservation, ...], tuple[tuple[str, ...], ...]]:
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError("capacity must be a non-negative integer")
    active = tuple(item for item in signals
                   if item.activation > 0.0 or item.change_magnitude > 0.0)
    groups = continuous_components(active, distance_threshold=distance_threshold)
    ranked = sorted(
        groups,
        key=lambda group: (
            -max(max(item.activation, item.change_magnitude) for item in group),
            min(sensory_signal_id(item) for item in group),
        ),
    )
    selected_groups = ranked[:capacity]
    selected = tuple(item for group in selected_groups for item in group)
    group_ids = tuple(tuple(sorted(sensory_signal_id(item) for item in group))
                      for group in selected_groups)
    return selected, group_ids


def run_threshold(threshold: float, *, rotation_degrees: float = 0.0) -> dict:
    signals = observations(rotation_degrees)
    components = continuous_components(signals, distance_threshold=threshold)
    selected, selected_groups = select_distance_groups(
        signals, distance_threshold=threshold, capacity=1
    )
    return {
        "distance_threshold": threshold,
        "input_signal_count": len(signals),
        "candidate_region_count": len(components),
        "candidate_region_sizes": sorted((len(group) for group in components), reverse=True),
        "selected_signal_count": len(selected),
        "selected_region_count": len(selected_groups),
        "selected_signal_ids": sorted(sensory_signal_id(item) for item in selected),
    }


def main() -> None:
    print(json.dumps([run_threshold(value) for value in DISTANCE_THRESHOLDS],
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
