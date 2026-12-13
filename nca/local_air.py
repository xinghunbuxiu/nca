"""A finite local air column for sensible heat and water-vapour storage.

This first-order column has no horizontal advection, condensation, clouds,
precipitation or radiative transfer of its own. Surface sensible heat is an
equal-and-opposite exchange; evaporated water enters the column vapour store.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class AirColumnProperties:
    dry_air_density_kg_m3: float
    depth_m: float
    specific_heat_j_kg_k: float

    def __post_init__(self) -> None:
        if not all(isfinite(v) for v in (
            self.dry_air_density_kg_m3, self.depth_m, self.specific_heat_j_kg_k
        )):
            raise ValueError("air-column properties must be finite")
        if min(self.dry_air_density_kg_m3, self.depth_m, self.specific_heat_j_kg_k) <= 0:
            raise ValueError("air-column density, depth and heat capacity must be positive")

    @property
    def dry_air_mass_kg_m2(self) -> float:
        return self.dry_air_density_kg_m3 * self.depth_m

    @property
    def areal_heat_capacity_j_m2_k(self) -> float:
        return self.dry_air_mass_kg_m2 * self.specific_heat_j_kg_k


@dataclass(frozen=True)
class AirColumnState:
    temperature_k: float
    water_vapour_kg_m2: float
    vapour_latent_energy_j_m2: float = 0.0

    def __post_init__(self) -> None:
        if not all(isfinite(v) for v in (
            self.temperature_k, self.water_vapour_kg_m2, self.vapour_latent_energy_j_m2
        )):
            raise ValueError("air-column state must be finite")
        if self.temperature_k <= 0 or self.water_vapour_kg_m2 < 0 or self.vapour_latent_energy_j_m2 < 0:
            raise ValueError("invalid air-column state")


@dataclass(frozen=True)
class AirColumnStep:
    state_before: AirColumnState
    state_after: AirColumnState
    sensible_heat_received_j_m2: float
    water_vapour_added_kg_m2: float
    latent_energy_stored_j_m2: float
    sensible_heat_flux_w_m2: float


def advance_air_column(
    state: AirColumnState,
    properties: AirColumnProperties,
    *,
    sensible_heat_flux_w_m2: float,
    evaporated_water_kg_m2: float,
    latent_heat_vaporization_j_kg: float,
    elapsed_seconds: float,
) -> AirColumnStep:
    """Advance air temperature and vapour stores from surface exchanges.

    Positive sensible flux is defined as energy leaving the surface and
    entering the air. Evaporation adds the same water mass removed from soil.
    Latent energy is tracked separately from air sensible temperature.
    """
    values = (sensible_heat_flux_w_m2, evaporated_water_kg_m2,
              latent_heat_vaporization_j_kg, elapsed_seconds)
    if not all(isfinite(v) for v in values):
        raise ValueError("exchange inputs must be finite")
    if evaporated_water_kg_m2 < 0 or latent_heat_vaporization_j_kg <= 0 or elapsed_seconds <= 0:
        raise ValueError("invalid water, latent heat or time step")
    sensible_energy = sensible_heat_flux_w_m2 * elapsed_seconds
    new_temperature = state.temperature_k + sensible_energy / properties.areal_heat_capacity_j_m2_k
    if not isfinite(new_temperature) or new_temperature <= 0:
        raise ValueError("air temperature step is non-physical; reduce elapsed_seconds")
    latent_energy = evaporated_water_kg_m2 * latent_heat_vaporization_j_kg
    after = AirColumnState(
        temperature_k=new_temperature,
        water_vapour_kg_m2=state.water_vapour_kg_m2 + evaporated_water_kg_m2,
        vapour_latent_energy_j_m2=state.vapour_latent_energy_j_m2 + latent_energy,
    )
    return AirColumnStep(
        state_before=state,
        state_after=after,
        sensible_heat_received_j_m2=sensible_energy,
        water_vapour_added_kg_m2=evaporated_water_kg_m2,
        latent_energy_stored_j_m2=latent_energy,
        sensible_heat_flux_w_m2=sensible_heat_flux_w_m2,
    )
