"""Test whether spatial grouping carries weak neighboring signals into attention.

Synthetic, calibrated-priority scenarios isolate the selection rule. This does
not claim that the values are physiological measurements.
"""
from __future__ import annotations

import json
from math import cos, pi, sin

from nca.attention import AttentionSelector, AttentionSignal
from nca.sensory_attention import sensory_signal_id
from nca.sensory_signal_bridge import SensorySignalObservation
from experiments.sensory_attention_granularity_99 import (
    GRANULARITIES,
    select_grouped_signals,
)


SCENARIOS = {
    "weak_neighbor_hitchhiking": {
        "description": "strong sector 0, weak adjacent sector 1, independent competitor sector 4",
        "items": ((0, 0.95), (1, 0.08), (4, 0.70)),
    },
    "expanding_contiguous_region": {
        "description": "one strong sector expands through two weak adjacent sectors; competitor is separate",
        "items": ((0, 0.92), (1, 0.12), (2, 0.10), (5, 0.72)),
    },
    "independent_competitors": {
        "description": "two independent strong regions, with a weak signal adjacent to the second",
        "items": ((0, 0.88), (4, 0.82), (5, 0.06)),
    },
}
WEAK_THRESHOLD = 0.25
SALIENT_THRESHOLD = 0.65


def make_observations(items: tuple[tuple[int, float], ...], sectors: int = 8):
    observations = []
    for sector, strength in items:
        angle = 2.0 * pi * (sector + 0.5) / sectors
        observations.append(SensorySignalObservation(
            source_tick=1,
            modality="mechanical_receptor",
            channel="controlled-response",
            location=(cos(angle), sin(angle)),
            activation=strength,
            change_magnitude=strength,
        ))
    return tuple(observations)


def run_scenario(name: str, *, capacity: int = 1) -> list[dict]:
    if name not in SCENARIOS:
        raise ValueError(f"unknown scenario: {name}")
    definition = SCENARIOS[name]
    observations = make_observations(definition["items"])
    priority_by_id = {
        sensory_signal_id(item): 0.5 * item.activation + 0.5 * item.change_magnitude
        for item in observations
    }
    rows = []

    for granularity in GRANULARITIES:
        if granularity == "channel":
            inputs = tuple(AttentionSignal(
                signal_id=sensory_signal_id(item),
                modality=item.modality,
                magnitude=item.activation,
                change_magnitude=item.change_magnitude,
            ) for item in observations)
            result = AttentionSelector().select(inputs, capacity=float(capacity))
            selected_ids = {item.signal_id for item in result.attended}
            selected_groups = len(selected_ids)
        else:
            selected, groups = select_grouped_signals(
                observations, granularity=granularity, capacity=capacity, sectors=8
            )
            selected_ids = {sensory_signal_id(item) for item in selected}
            selected_groups = len(groups)

        selected_priorities = [priority_by_id[item] for item in selected_ids]
        missed_priorities = [
            priority for signal_id, priority in priority_by_id.items()
            if signal_id not in selected_ids
        ]
        selected_sectors = sorted({
            sector for sector, strength in definition["items"]
            if sensory_signal_id(make_observations(((sector, strength),))[0]) in selected_ids
        })
        rows.append({
            "scenario": name,
            "description": definition["description"],
            "granularity": granularity,
            "capacity": capacity,
            "budget_unit": {
                "channel": "receptor_channel",
                "local_position": "active_body_sector",
                "spatial_region": "circularly_connected_active_sector_region",
            }[granularity],
            "candidate_group_count": selected_groups,
            "input_signal_count": len(observations),
            "selected_signal_count": len(selected_ids),
            "selected_weak_signal_count": sum(value < WEAK_THRESHOLD for value in selected_priorities),
            "missed_salient_signal_count": sum(value >= SALIENT_THRESHOLD for value in missed_priorities),
            "selected_priorities": sorted(selected_priorities, reverse=True),
            "missed_priorities": sorted(missed_priorities, reverse=True),
            "selected_sectors": selected_sectors,
        })
    return rows


def main() -> None:
    results = [
        row
        for scenario in SCENARIOS
        for row in run_scenario(scenario, capacity=1)
    ]
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
