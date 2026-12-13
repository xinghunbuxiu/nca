"""Continuous physical properties and state of one local surface patch.

A patch is not a semantic material category. Its measured/selected physical
parameters determine its response. Values must be supplied by observations,
literature, or explicitly labelled experiment assumptions.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.atmospheric_transfer import NeutralVapourTransferProperties
from nca.condensate_fate import SurfaceLiquidWaterProperties, SurfaceLiquidWaterState
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState


@dataclass(frozen=True)
class SurfacePatchProperties:
    thermal: SurfaceThermalProperties
    liquid_water: SurfaceLiquidWaterProperties
    momentum_roughness_length_m: float
    scalar_roughness_length_m: float

    def __post_init__(self) -> None:
        values = (
            self.momentum_roughness_length_m,
            self.scalar_roughness_length_m,
        )
        if not all(isfinite(value) and value > 0 for value in values):
            raise ValueError("surface roughness lengths must be finite and positive")

    def validate_state(self, state: "SurfacePatchState") -> None:
        if state.liquid_water.storage_kg_m2 > self.liquid_water.retention_capacity_kg_m2:
            raise ValueError("surface liquid storage exceeds this patch's retention capacity")

    def transfer_properties(
        self,
        *,
        wind_speed_m_s: float,
        measurement_height_m: float,
        air_temperature_k: float,
    ) -> NeutralVapourTransferProperties:
        """Build aerodynamic inputs from this patch's roughness parameters."""
        return NeutralVapourTransferProperties(
            wind_speed_m_s=wind_speed_m_s,
            measurement_height_m=measurement_height_m,
            momentum_roughness_length_m=self.momentum_roughness_length_m,
            scalar_roughness_length_m=self.scalar_roughness_length_m,
            air_temperature_k=air_temperature_k,
        )


@dataclass(frozen=True)
class SurfacePatchState:
    thermal: SurfaceThermalState
    liquid_water: SurfaceLiquidWaterState
