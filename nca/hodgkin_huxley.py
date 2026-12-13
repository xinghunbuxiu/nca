"""Configurable Hodgkin-Huxley membrane dynamics.

The included reference parameter set is explicitly the classical squid giant
axon model, not a mammalian or preoptic-neuron parameterization.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, expm1, isfinite


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _vtrap(value: float, scale: float) -> float:
    """Return value / (1 - exp(-value / scale)) without the 0/0 singularity."""
    ratio = value / scale
    if abs(ratio) < 1e-7:
        return scale * (1.0 + ratio / 2.0)
    return value / (-expm1(-ratio))


def gating_rates(voltage_mv: float) -> dict[str, tuple[float, float]]:
    """Classic HH alpha/beta rates for voltage in mV, rates in ms^-1.

    Voltage convention is the original absolute membrane potential convention
    used by the commonly reproduced squid-axon parameterization (rest near
    -65 mV).
    """
    v = _finite(voltage_mv, "voltage_mv")
    alpha_m = 0.1 * _vtrap(v + 40.0, 10.0)
    beta_m = 4.0 * exp(-(v + 65.0) / 18.0)
    alpha_h = 0.07 * exp(-(v + 65.0) / 20.0)
    beta_h = 1.0 / (1.0 + exp(-(v + 35.0) / 10.0))
    alpha_n = 0.01 * _vtrap(v + 55.0, 10.0)
    beta_n = 0.125 * exp(-(v + 65.0) / 80.0)
    return {"m": (alpha_m, beta_m), "h": (alpha_h, beta_h), "n": (alpha_n, beta_n)}


@dataclass(frozen=True)
class HodgkinHuxleyParameters:
    capacitance_uf_per_cm2: float
    sodium_max_conductance_ms_per_cm2: float
    potassium_max_conductance_ms_per_cm2: float
    leak_conductance_ms_per_cm2: float
    sodium_reversal_mv: float
    potassium_reversal_mv: float
    leak_reversal_mv: float
    initial_voltage_mv: float
    time_step_ms: float

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            _finite(getattr(self, name), name)
        for name in (
            "capacitance_uf_per_cm2",
            "sodium_max_conductance_ms_per_cm2",
            "potassium_max_conductance_ms_per_cm2",
            "leak_conductance_ms_per_cm2",
            "time_step_ms",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        # This implementation uses explicit Euler for voltage. Keep the step
        # small relative to the fastest classic HH gate time constants.
        if self.time_step_ms > 0.05:
            raise ValueError("time_step_ms must not exceed 0.05 ms")


def squid_giant_axon_1952_parameters(
    time_step_ms: float = 0.01,
) -> HodgkinHuxleyParameters:
    """Return the classical HH squid-axon set; not mammalian neuron data."""
    return HodgkinHuxleyParameters(
        capacitance_uf_per_cm2=1.0,
        sodium_max_conductance_ms_per_cm2=120.0,
        potassium_max_conductance_ms_per_cm2=36.0,
        leak_conductance_ms_per_cm2=0.3,
        sodium_reversal_mv=50.0,
        potassium_reversal_mv=-77.0,
        leak_reversal_mv=-54.387,
        initial_voltage_mv=-65.0,
        time_step_ms=time_step_ms,
    )


@dataclass(frozen=True)
class HodgkinHuxleyFrame:
    tick: int
    time_ms: float
    voltage_mv: float
    sodium_activation_m: float
    sodium_inactivation_h: float
    potassium_activation_n: float
    sodium_conductance_ms_per_cm2: float
    potassium_conductance_ms_per_cm2: float
    sodium_current_ua_per_cm2: float
    potassium_current_ua_per_cm2: float
    leak_current_ua_per_cm2: float
    applied_current_ua_per_cm2: float
    net_membrane_current_ua_per_cm2: float


class HodgkinHuxleyMembrane:
    """Single isopotential compartment with Na, K and leak currents.

    Gate variables use the Rush-Larsen exact update for a gate at the old
    voltage. Voltage uses explicit Euler. This produces a membrane action
    potential when the supplied parameters and current waveform support one.
    It does not model spatial propagation along an axon.
    """

    def __init__(self, parameters: HodgkinHuxleyParameters) -> None:
        if not isinstance(parameters, HodgkinHuxleyParameters):
            raise TypeError("parameters must be HodgkinHuxleyParameters")
        self.parameters = parameters
        self._voltage = parameters.initial_voltage_mv
        self._gates = self._steady_state_gates(self._voltage)
        self._tick = 0

    @staticmethod
    def _steady_state_gates(voltage_mv: float) -> dict[str, float]:
        rates = gating_rates(voltage_mv)
        return {
            name: alpha / (alpha + beta)
            for name, (alpha, beta) in rates.items()
        }

    @property
    def voltage_mv(self) -> float:
        return self._voltage

    @property
    def gates(self) -> dict[str, float]:
        return dict(self._gates)

    @property
    def tick(self) -> int:
        return self._tick

    def step(self, applied_current_ua_per_cm2: float = 0.0) -> HodgkinHuxleyFrame:
        applied = _finite(applied_current_ua_per_cm2, "applied_current")
        p = self.parameters
        old_v = self._voltage
        rates = gating_rates(old_v)

        # Exact first-order gate update with voltage held at its old value.
        for name, (alpha, beta) in rates.items():
            total = alpha + beta
            steady = alpha / total
            self._gates[name] = steady + (
                self._gates[name] - steady
            ) * exp(-p.time_step_ms * total)
            self._gates[name] = min(1.0, max(0.0, self._gates[name]))

        m = self._gates["m"]
        h = self._gates["h"]
        n = self._gates["n"]
        g_na = p.sodium_max_conductance_ms_per_cm2 * (m ** 3) * h
        g_k = p.potassium_max_conductance_ms_per_cm2 * (n ** 4)
        i_na = g_na * (old_v - p.sodium_reversal_mv)
        i_k = g_k * (old_v - p.potassium_reversal_mv)
        i_l = p.leak_conductance_ms_per_cm2 * (old_v - p.leak_reversal_mv)
        ionic = i_na + i_k + i_l
        net = applied - ionic
        self._voltage = old_v + p.time_step_ms * net / p.capacitance_uf_per_cm2
        if not isfinite(self._voltage):
            raise ArithmeticError("membrane voltage became non-finite")

        frame = HodgkinHuxleyFrame(
            tick=self._tick,
            time_ms=self._tick * p.time_step_ms,
            voltage_mv=self._voltage,
            sodium_activation_m=m,
            sodium_inactivation_h=h,
            potassium_activation_n=n,
            sodium_conductance_ms_per_cm2=g_na,
            potassium_conductance_ms_per_cm2=g_k,
            sodium_current_ua_per_cm2=i_na,
            potassium_current_ua_per_cm2=i_k,
            leak_current_ua_per_cm2=i_l,
            applied_current_ua_per_cm2=applied,
            net_membrane_current_ua_per_cm2=net,
        )
        self._tick += 1
        return frame

    def reset(self) -> None:
        self._voltage = self.parameters.initial_voltage_mv
        self._gates = self._steady_state_gates(self._voltage)
        self._tick = 0
