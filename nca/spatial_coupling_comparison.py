"""Independent-cell versus periodic nearest-neighbor diffusion comparison."""
from dataclasses import dataclass
from math import isfinite
from typing import Iterable

@dataclass(frozen=True)
class CouplingFrame:
    tick: int
    external_loads: tuple[float, ...]
    local_states: tuple[float, ...]
    coupled_states: tuple[float, ...]

class SpatialCouplingComparison:
    def __init__(self, *, sample_count=32, response_rate=0.5, diffusion_rate=0.0):
        if not isinstance(sample_count, int) or isinstance(sample_count, bool) or sample_count < 3:
            raise ValueError("sample_count must be an integer >= 3")
        response, diffusion = float(response_rate), float(diffusion_rate)
        if not isfinite(response) or not 0.0 < response <= 1.0:
            raise ValueError("response_rate must be finite and in (0, 1]")
        if not isfinite(diffusion) or not 0.0 <= diffusion <= 0.5:
            raise ValueError("diffusion_rate must be finite and in [0, 0.5]")
        self.sample_count, self.response_rate, self.diffusion_rate = sample_count, response, diffusion
        self._local = [0.0] * sample_count
        self._coupled = [0.0] * sample_count
        self._tick = 0

    def update(self, inputs: Iterable[tuple[int, float]]) -> CouplingFrame:
        loads = [0.0] * self.sample_count
        for index, raw in inputs:
            if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < self.sample_count:
                raise ValueError("input index must be an in-range integer")
            value = float(raw)
            if not isfinite(value) or not 0.0 <= value <= 1.0:
                raise ValueError("input value must be finite and in [0, 1]")
            loads[index] = max(loads[index], value)
        a = self.response_rate
        self._local = [x + a * (u - x) for x, u in zip(self._local, loads)]
        z = [x + a * (u - x) for x, u in zip(self._coupled, loads)]
        d, n = self.diffusion_rate, self.sample_count
        self._coupled = [v + d * (z[(i-1) % n] - 2.0*v + z[(i+1) % n]) for i, v in enumerate(z)]
        frame = CouplingFrame(self._tick, tuple(loads), tuple(self._local), tuple(self._coupled))
        self._tick += 1
        return frame

    def reset(self):
        self._local = [0.0] * self.sample_count
        self._coupled = [0.0] * self.sample_count
        self._tick = 0