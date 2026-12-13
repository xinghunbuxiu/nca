"""Minimal inhibitory disinhibitory motif for preoptic circuit experiments.

A inhibits B; B inhibits target C. Increasing A can therefore reduce B's
inhibitory output onto C and disinhibit C. Activities and connection strengths
are normalized experimental proxies, not measured neural firing rates.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


def _unit_interval(value: float, name: str) -> float:
    result = float(value)
    if not isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return result


@dataclass(frozen=True)
class DisinhibitoryCircuitParameters:
    intermediate_baseline_activity: float
    target_baseline_activity: float
    upstream_to_intermediate_strength: float
    intermediate_to_target_strength: float

    def __post_init__(self) -> None:
        for name in (
            "intermediate_baseline_activity",
            "target_baseline_activity",
            "upstream_to_intermediate_strength",
            "intermediate_to_target_strength",
        ):
            _unit_interval(getattr(self, name), name)


@dataclass(frozen=True)
class DisinhibitoryCircuitFrame:
    tick: int
    upstream_inhibitory_activity: float
    upstream_inhibitory_drive: float
    intermediate_activity: float
    intermediate_inhibitory_drive: float
    target_activity_proxy: float


class DisinhibitoryCircuit:
    """Evaluate one synchronous, memoryless inhibitory chain per input sample.

    This is a sign/topology experiment. It omits membrane dynamics, synaptic
    kinetics, receptor types, delays, stochasticity, and recurrent feedback.
    """

    def __init__(self, parameters: DisinhibitoryCircuitParameters) -> None:
        if not isinstance(parameters, DisinhibitoryCircuitParameters):
            raise TypeError("parameters must be DisinhibitoryCircuitParameters")
        self.parameters = parameters
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def step(self, upstream_inhibitory_activity: float) -> DisinhibitoryCircuitFrame:
        upstream = _unit_interval(
            upstream_inhibitory_activity, "upstream_inhibitory_activity"
        )
        p = self.parameters

        # A's inhibitory drive suppresses B's baseline activity.
        upstream_drive = upstream * p.upstream_to_intermediate_strength
        intermediate = p.intermediate_baseline_activity * (1.0 - upstream_drive)

        # B's remaining activity inhibits target C.
        intermediate_drive = intermediate * p.intermediate_to_target_strength
        target = p.target_baseline_activity * (1.0 - intermediate_drive)

        frame = DisinhibitoryCircuitFrame(
            tick=self._tick,
            upstream_inhibitory_activity=upstream,
            upstream_inhibitory_drive=upstream_drive,
            intermediate_activity=intermediate,
            intermediate_inhibitory_drive=intermediate_drive,
            target_activity_proxy=target,
        )
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._tick = 0
