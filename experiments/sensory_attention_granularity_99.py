"""Compare channel, local-position, and contiguous-region attention budgets.

This is a selection-only experiment. It does not change the production
AttentionSelector or write episodic memories.
"""
from __future__ import annotations

import json
from collections import defaultdict
from math import atan2, floor, pi
from typing import Iterable

from nca.active_exploration import MotorCommand
from nca.attention import AttentionSelector
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject
from nca.sensory_signal_bridge import SensorySignalObservation, touch_signals
from nca.sensory_attention import sensory_signal_id


GRANULARITIES = ("channel", "local_position", "spatial_region")


def _sector(signal: SensorySignalObservation, sectors: int) -> int:
    angle = atan2(signal.location[1], signal.location[0]) % (2.0 * pi)
    return int(floor(angle / (2.0 * pi / sectors))) % sectors


def _regions(active_sectors: set[int], sectors: int) -> dict[int, int]:
    """Return circular connected-component IDs for active sector indices."""
    result: dict[int, int] = {}
    remaining = set(active_sectors)
    while remaining:
        seed = min(remaining)
        stack = [seed]
        component = set()
        while stack:
            current = stack.pop()
            if current in component:
                continue
            component.add(current)
            for neighbor in ((current - 1) % sectors, (current + 1) % sectors):
                if neighbor in remaining and neighbor not in component:
                    stack.append(neighbor)
        remaining -= component
        region_id = min(component)
        for sector_index in component:
            result[sector_index] = region_id
    return result


def select_grouped_signals(
    signals: Iterable[SensorySignalObservation],
    *,
    granularity: str,
    capacity: int,
    sectors: int = 8,
) -> tuple[tuple[SensorySignalObservation, ...], tuple[str, ...]]:
    """Select whole groups; a group consumes one budget unit.

    Group priority is the maximum member-channel priority, not the sum. This
    avoids counting two correlated channels at one location as two independent
    sources of priority. All active member channels of a selected group remain
    visible to downstream measurement.
    """
    if granularity not in GRANULARITIES:
        raise ValueError("unknown attention granularity")
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError("capacity must be a non-negative integer")
    if not isinstance(sectors, int) or isinstance(sectors, bool) or sectors < 2:
        raise ValueError("sectors must be an integer >= 2")

    items = tuple(signals)
    active = tuple(item for item in items
                   if item.activation > 0.0 or item.change_magnitude > 0.0)
    sector_by_id = {sensory_signal_id(item): _sector(item, sectors) for item in active}
    active_sectors = set(sector_by_id.values())
    region_by_sector = _regions(active_sectors, sectors)

    groups: dict[str, list[SensorySignalObservation]] = defaultdict(list)
    priorities: dict[str, list[float]] = defaultdict(list)
    for item in active:
        signal_id = sensory_signal_id(item)
        sector_index = sector_by_id[signal_id]
        priority = 0.5 * item.activation + 0.5 * item.change_magnitude
        if granularity == "channel":
            group_id = f"channel:{signal_id}"
        elif granularity == "local_position":
            group_id = f"position:{sector_index:02d}"
        else:
            group_id = f"region:{region_by_sector[sector_index]:02d}"
        groups[group_id].append(item)
        priorities[group_id].append(priority)

    ranked = sorted(
        groups,
        key=lambda group_id: (-max(priorities[group_id]), group_id),
    )
    selected_group_ids = tuple(ranked[:capacity])
    selected_ids = {
        sensory_signal_id(item)
        for group_id in selected_group_ids
        for item in groups[group_id]
    }
    selected = tuple(item for item in active if sensory_signal_id(item) in selected_ids)
    return selected, selected_group_ids


def _make_world(second_position: tuple[float, float]) -> EmbodiedWorld:
    return EmbodiedWorld((
        PhysicalObject("hidden-contact-a", (0.4, 0.0), 0.25, 0.9, 0.7),
        PhysicalObject("hidden-contact-b", second_position, 0.25, 0.9, 0.7),
    ))


def run_case(name: str, second_position: tuple[float, float]) -> list[dict]:
    world = _make_world(second_position)
    body = Body(position=(0.0, 0.0))
    step = world.execute(body, MotorCommand(f"two-contact-{name}", (0.0, 0.0), 0.8))
    sensor = AdaptiveCellularTouchSensor(sectors=8)
    transduced = sensor.read(step.perceptions)
    signals = touch_signals(transduced, sectors=8)
    active = tuple(item for item in signals
                   if item.activation > 0.0 or item.change_magnitude > 0.0)
    if step.contact_count != 2 or not active:
        raise RuntimeError(f"{name}: expected two contacts and active receptor channels")

    rows = []
    for granularity in GRANULARITIES:
        for capacity in (1, 2):
            if granularity == "channel":
                selected_ids = set(
                    item.signal_id
                    for item in AttentionSelector().select(
                        tuple(
                            __import__("nca.attention", fromlist=["AttentionSignal"]).AttentionSignal(
                                sensory_signal_id(signal), signal.modality,
                                signal.activation, signal.change_magnitude,
                            )
                            for signal in active
                        ),
                        capacity=float(capacity),
                    ).attended
                )
                selected = tuple(item for item in active
                                 if sensory_signal_id(item) in selected_ids)
                group_ids = tuple(f"channel:{value}" for value in sorted(selected_ids))
            else:
                selected, group_ids = select_grouped_signals(
                    active, granularity=granularity, capacity=capacity, sectors=8
                )
            selected_sectors = sorted({_sector(item, 8) for item in selected})
            rows.append({
                "scenario": name,
                "world_contact_count": step.contact_count,
                "granularity": granularity,
                "capacity": capacity,
                "budget_unit": {
                    "channel": "receptor_channel",
                    "local_position": "active_body_sector",
                    "spatial_region": "circularly_connected_active_sector_region",
                }[granularity],
                "selected_group_count": len(group_ids),
                "active_channel_count": len(active),
                "selected_channel_count": len(selected),
                "unattended_channel_count": len(active) - len(selected),
                "selected_sector_count": len(selected_sectors),
                "selected_sectors": selected_sectors,
                "selected_signal_ids": [sensory_signal_id(item) for item in selected],
            })
    return rows


def main() -> None:
    # The first case reproduces prototype 98's separated sectors (0 and 2).
    # The second moves the second contact into the adjacent sector (1).
    results = (
        run_case("separated_contacts", (0.0, 0.4))
        + run_case("adjacent_contacts", (0.2571, 0.3064))
    )
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
