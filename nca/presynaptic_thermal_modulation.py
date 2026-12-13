"""Presynaptic thermal modulation of calcium and inhibitory-release proxies.

Temperature is an explicit local preoptic input. Each terminal has its own
signed sensitivity because terminal responses are heterogeneous. Outputs are
dimensionless proxies, not measured calcium concentrations or transmitter
release rates.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


def _unit(value: float, name: str) -> float:
    result = float(value)
    if not isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return result


@dataclass(frozen=True)
class PresynapticTerminalParameters:
    terminal_id: str
    reference_temperature_k: float
    baseline_calcium_proxy: float
    calcium_temperature_sensitivity_per_k: float
    baseline_release_proxy: float
    release_gain_per_calcium_proxy: float

    def __post_init__(self) -> None:
        if not isinstance(self.terminal_id, str) or not self.terminal_id.strip():
            raise ValueError("terminal_id must be a non-empty string")
        if not isfinite(self.reference_temperature_k) or self.reference_temperature_k <= 0:
            raise ValueError("reference_temperature_k must be finite and positive")
        _unit(self.baseline_calcium_proxy, "baseline_calcium_proxy")
        if not isfinite(self.calcium_temperature_sensitivity_per_k):
            raise ValueError("calcium_temperature_sensitivity_per_k must be finite")
        _unit(self.baseline_release_proxy, "baseline_release_proxy")
        if not isfinite(self.release_gain_per_calcium_proxy) or self.release_gain_per_calcium_proxy < 0:
            raise ValueError("release_gain_per_calcium_proxy must be finite and non-negative")


@dataclass(frozen=True)
class PresynapticTerminalState:
    terminal_id: str
    local_preoptic_temperature_k: float
    temperature_excursion_k: float
    calcium_proxy: float
    calcium_change_proxy: float
    inhibitory_release_proxy: float


@dataclass(frozen=True)
class PresynapticThermalFrame:
    tick: int
    terminals: tuple[PresynapticTerminalState, ...]


class PresynapticThermalModulator:
    """Map local POA temperature to per-terminal calcium/release proxies.

    The signed temperature coefficient allows increasing, decreasing, or
    temperature-insensitive terminal responses. No cross-terminal averaging
    is performed. Each call is a memoryless sample; kinetics are not inferred.
    """

    def __init__(self, terminals: tuple[PresynapticTerminalParameters, ...]) -> None:
        if not isinstance(terminals, tuple) or not terminals:
            raise ValueError("terminals must be a non-empty tuple")
        if any(not isinstance(item, PresynapticTerminalParameters) for item in terminals):
            raise TypeError("each terminal must use PresynapticTerminalParameters")
        ids = [item.terminal_id for item in terminals]
        if len(ids) != len(set(ids)):
            raise ValueError("terminal IDs must be unique")
        self._terminals = terminals
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def step(self, local_preoptic_temperature_k: float) -> PresynapticThermalFrame:
        temperature = float(local_preoptic_temperature_k)
        if not isfinite(temperature) or temperature <= 0:
            raise ValueError("local_preoptic_temperature_k must be finite and positive")

        states = []
        for parameters in self._terminals:
            excursion = temperature - parameters.reference_temperature_k
            calcium = parameters.baseline_calcium_proxy + (
                parameters.calcium_temperature_sensitivity_per_k * excursion
            )
            calcium = min(1.0, max(0.0, calcium))
            calcium_change = calcium - parameters.baseline_calcium_proxy
            release = parameters.baseline_release_proxy + (
                parameters.release_gain_per_calcium_proxy * calcium_change
            )
            release = min(1.0, max(0.0, release))
            states.append(PresynapticTerminalState(
                terminal_id=parameters.terminal_id,
                local_preoptic_temperature_k=temperature,
                temperature_excursion_k=excursion,
                calcium_proxy=calcium,
                calcium_change_proxy=calcium_change,
                inhibitory_release_proxy=release,
            ))

        frame = PresynapticThermalFrame(self._tick, tuple(states))
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._tick = 0
