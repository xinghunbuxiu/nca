"""Single-compartment conductance-based membrane integration.

This is a passive postsynaptic membrane model. Synaptic inputs are explicit
conductances with reversal potentials; voltage-gated spike generation and
synaptic conductance kinetics are intentionally not included.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True)
class MembraneParameters:
    capacitance_uf_per_cm2: float
    leak_conductance_ms_per_cm2: float
    leak_reversal_mv: float
    excitatory_reversal_mv: float
    inhibitory_reversal_mv: float
    initial_voltage_mv: float
    time_step_ms: float
    spike_threshold_mv: float

    def __post_init__(self) -> None:
        for name in (
            "capacitance_uf_per_cm2",
            "leak_conductance_ms_per_cm2",
            "leak_reversal_mv",
            "excitatory_reversal_mv",
            "inhibitory_reversal_mv",
            "initial_voltage_mv",
            "time_step_ms",
            "spike_threshold_mv",
        ):
            _finite(getattr(self, name), name)
        if self.capacitance_uf_per_cm2 <= 0:
            raise ValueError("capacitance must be positive")
        if self.leak_conductance_ms_per_cm2 <= 0:
            raise ValueError("leak conductance must be positive")
        if self.time_step_ms <= 0:
            raise ValueError("time_step_ms must be positive")


@dataclass(frozen=True)
class MembraneFrame:
    tick: int
    voltage_mv: float
    excitatory_conductance_ms_per_cm2: float
    inhibitory_conductance_ms_per_cm2: float
    leak_current_ua_per_cm2: float
    excitatory_current_ua_per_cm2: float
    inhibitory_current_ua_per_cm2: float
    net_current_ua_per_cm2: float
    voltage_change_mv: float
    threshold_margin_mv: float


class PassiveConductanceMembrane:
    """Integrate C*dV/dt = sum(g_i * (E_i - V)) using explicit Euler.

    Conductances are supplied at every step. The caller controls their time
    course. A conservative Euler bound prevents a single-step overshoot:
    dt * total_conductance / C <= 1.
    """

    def __init__(self, parameters: MembraneParameters) -> None:
        if not isinstance(parameters, MembraneParameters):
            raise TypeError("parameters must be MembraneParameters")
        self.parameters = parameters
        self._voltage = parameters.initial_voltage_mv
        self._tick = 0

    @property
    def voltage_mv(self) -> float:
        return self._voltage

    @property
    def tick(self) -> int:
        return self._tick

    def step(
        self,
        excitatory_conductance_ms_per_cm2: float,
        inhibitory_conductance_ms_per_cm2: float,
    ) -> MembraneFrame:
        ge = _finite(excitatory_conductance_ms_per_cm2, "excitatory_conductance")
        gi = _finite(inhibitory_conductance_ms_per_cm2, "inhibitory_conductance")
        if ge < 0 or gi < 0:
            raise ValueError("synaptic conductances must be non-negative")

        p = self.parameters
        total_g = p.leak_conductance_ms_per_cm2 + ge + gi
        if p.time_step_ms * total_g / p.capacitance_uf_per_cm2 > 1.0:
            raise ValueError("time step is too large for the supplied total conductance")

        leak_current = p.leak_conductance_ms_per_cm2 * (
            p.leak_reversal_mv - self._voltage
        )
        excitatory_current = ge * (p.excitatory_reversal_mv - self._voltage)
        inhibitory_current = gi * (p.inhibitory_reversal_mv - self._voltage)
        net_current = leak_current + excitatory_current + inhibitory_current
        delta_v = (
            p.time_step_ms * net_current / p.capacitance_uf_per_cm2
        )
        self._voltage += delta_v

        frame = MembraneFrame(
            tick=self._tick,
            voltage_mv=self._voltage,
            excitatory_conductance_ms_per_cm2=ge,
            inhibitory_conductance_ms_per_cm2=gi,
            leak_current_ua_per_cm2=leak_current,
            excitatory_current_ua_per_cm2=excitatory_current,
            inhibitory_current_ua_per_cm2=inhibitory_current,
            net_current_ua_per_cm2=net_current,
            voltage_change_mv=delta_v,
            threshold_margin_mv=p.spike_threshold_mv - self._voltage,
        )
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._voltage = self.parameters.initial_voltage_mv
        self._tick = 0
