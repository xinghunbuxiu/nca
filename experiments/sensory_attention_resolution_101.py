"""Measure how angular discretization changes spatial attention grouping.

Synthetic receptor locations are held fixed while the number of body sectors
changes. This isolates a representational boundary effect, not a neural fact.
"""
from __future__ import annotations

import json
from math import cos, pi, sin

from nca.sensory_signal_bridge import SensorySignalObservation
from experiments.sensory_attention_granularity_99 import select_grouped_signals


ANGLES_DEGREES = (0.0, 20.0, 44.0, 179.0, -179.0)
RESOLUTIONS = (8, 16, 32)


def observations():
    return tuple(
        SensorySignalObservation(
            source_tick=1,
            modality="mechanical_receptor",
            channel="resolution-probe",
            location=(cos(angle * pi / 180.0), sin(angle * pi / 180.0)),
            activation=0.7,
            change_magnitude=0.7,
        )
        for angle in ANGLES_DEGREES
    )


def run_resolution(sectors: int) -> dict:
    signals = observations()
    _, local_groups = select_grouped_signals(
        signals, granularity="local_position", capacity=10, sectors=sectors
    )
    _, spatial_groups = select_grouped_signals(
        signals, granularity="spatial_region", capacity=10, sectors=sectors
    )
    return {
        "sectors": sectors,
        "angular_width_degrees": 360.0 / sectors,
        "input_signal_count": len(signals),
        "local_position_group_count": len(local_groups),
        "spatial_region_group_count": len(spatial_groups),
        "local_position_groups": list(local_groups),
        "spatial_region_groups": list(spatial_groups),
    }


def main() -> None:
    print(json.dumps([run_resolution(value) for value in RESOLUTIONS],
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
