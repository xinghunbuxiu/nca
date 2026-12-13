"""Experimental adaptation dynamics for distinct mechanical receptor channels.

The model distinguishes change-sensitive (phasic) and sustained (tonic)
responses. Its parameters are dimensionless per-step abstractions, not
physiological constants or calibrated neural firing rates.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import isfinite


class AdaptationMode(str, Enum):
    CHANGE_SENSITIVE = "change_sensitive"
    SUSTAINED = "sustained"


@dataclass(frozen=True)
class AdaptationParameters:
    mode: AdaptationMode
    threshold: float = 0.0
    gain: float = 1.0
    adaptation_rate: float = 0.25
    adaptation_depth: float = 0.8

    def __post_init__(self) -> None:
        if not isinstance(self.mode, AdaptationMode):
            raise ValueError("mode must be an AdaptationMode")
        for name in ("threshold", "gain", "adaptation_rate", "adaptation_depth"):
            value = float(getattr(self, name))
            if not isfinite(value):
                raise ValueError(f"{name} must be finite")
            if name in ("threshold", "gain") and value < 0.0:
                raise ValueError(f"{name} must be non-negative")
            if name in ("adaptation_rate", "adaptation_depth") and not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")


@dataclass(frozen=True)
class AdaptationResponse:
    tick: int
    input_strain: float
    signal: float
    change_magnitude: float
    adaptation_state: float


class AdaptiveMechanoreceptor:
    """Stateful receptor-channel abstraction driven by sequential strain.

    CHANGE_SENSITIVE responds to changes between consecutive samples,
    including stimulus onset and release. SUSTAINED responds to strain level
    while an internal adaptation state gradually attenuates its output.
    """

    def __init__(self, parameters: AdaptationParameters) -> None:
        if not isinstance(parameters, AdaptationParameters):
            raise TypeError("parameters must be AdaptationParameters")
        self.parameters = parameters
        self._previous_strain = 0.0
        self._adaptation_state = 0.0
        self._tick = 0

    @property
    def tick(self) -> int:
        return self._tick

    def reset(self) -> None:
        self._previous_strain = 0.0
        self._adaptation_state = 0.0
        self._tick = 0

    def step(self, strain: float) -> AdaptationResponse:
        value = float(strain)
        if not isfinite(value) or value < 0.0:
            raise ValueError("strain must be finite and non-negative")

        change = abs(value - self._previous_strain)
        drive = max(0.0, value - self.parameters.threshold) * self.parameters.gain

        if self.parameters.mode is AdaptationMode.CHANGE_SENSITIVE:
            signal = min(1.0, change * self.parameters.gain)
        else:
            rate = self.parameters.adaptation_rate
            if drive > 0.0:
                self._adaptation_state += rate * (1.0 - self._adaptation_state)
            else:
                self._adaptation_state *= 1.0 - rate
            attenuation = self.parameters.adaptation_depth * self._adaptation_state
            signal = min(1.0, drive * (1.0 - attenuation))

        response = AdaptationResponse(
            tick=self._tick,
            input_strain=value,
            signal=signal,
            change_magnitude=change,
            adaptation_state=self._adaptation_state,
        )
        self._previous_strain = value
        self._tick += 1
        return response
