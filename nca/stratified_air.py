"""Conservative vertically layered air column for canopy microclimate.

This is an explicit finite-volume exchange skeleton, not a turbulence closure.
Adjacent-layer transfer conductances must be supplied from measured data,
validated literature, or clearly labelled experimental configurations.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from nca.local_air import AirColumnProperties
from nca.vapour_thermodynamics import (
    AirMoistureState, CondensationStep, diagnose_air_moisture,
    equilibrate_condensation,
)


@dataclass(frozen=True)
class AirLayer:
    layer_id: str
    bottom_height_m: float
    top_height_m: float
    properties: AirColumnProperties
    state: AirMoistureState

    def __post_init__(self) -> None:
        if not self.layer_id or not all(isfinite(v) for v in (
            self.bottom_height_m, self.top_height_m
        )):
            raise ValueError("air layer requires an ID and finite bounds")
        if self.bottom_height_m < 0 or self.top_height_m <= self.bottom_height_m:
            raise ValueError("air-layer bounds must have positive thickness above ground")
        if abs(self.properties.depth_m - (self.top_height_m - self.bottom_height_m)) > 1e-9:
            raise ValueError("air-column depth must equal geometric layer thickness")


@dataclass(frozen=True)
class AirLayerExchange:
    lower_layer_id: str
    upper_layer_id: str
    sensible_conductance_w_m2_k: float
    vapour_conductance_kg_dry_air_m2_s: float

    def __post_init__(self) -> None:
        if (not self.lower_layer_id or not self.upper_layer_id
                or self.lower_layer_id == self.upper_layer_id):
            raise ValueError("an exchange must connect two distinct identified layers")
        if not all(isfinite(v) and v >= 0 for v in (
            self.sensible_conductance_w_m2_k,
            self.vapour_conductance_kg_dry_air_m2_s,
        )):
            raise ValueError("interlayer conductances must be finite and non-negative")


@dataclass(frozen=True)
class AirLayerSource:
    """Integrated local input over one step, per unit ground area."""
    layer_id: str
    sensible_energy_j_m2: float
    vapour_mass_kg_m2: float

    def __post_init__(self) -> None:
        if not self.layer_id or not all(isfinite(v) for v in (
            self.sensible_energy_j_m2, self.vapour_mass_kg_m2
        )):
            raise ValueError("layer source values must be finite")
        if self.vapour_mass_kg_m2 < 0:
            raise ValueError("local vapour source cannot remove water")


@dataclass(frozen=True)
class AirLayerStep:
    layer_id: str
    state_before: AirMoistureState
    state_after_exchange: AirMoistureState
    state_after_condensation: AirMoistureState
    sensible_source_energy_j_m2: float
    interlayer_sensible_energy_j_m2: float
    interlayer_vapour_mass_kg_m2: float
    source_vapour_latent_energy_j_m2: float
    interlayer_vapour_latent_energy_j_m2: float
    vapour_latent_energy_before_j_m2: float
    vapour_latent_energy_after_j_m2: float
    sensible_storage_change_j_m2: float
    moist_energy_balance_residual_j_m2: float
    condensation: CondensationStep


@dataclass(frozen=True)
class StratifiedAirStep:
    layers_after: tuple[AirLayer, ...]
    layer_steps: tuple[AirLayerStep, ...]
    sensible_exchange_residual_j_m2: float
    vapour_exchange_residual_kg_m2: float
    water_balance_residual_kg_m2: float
    sensible_energy_balance_residual_j_m2: float
    initial_vapour_latent_energy_j_m2: float
    final_vapour_latent_energy_j_m2: float
    source_vapour_latent_energy_j_m2: float
    moist_energy_balance_residual_j_m2: float


def advance_stratified_air(
    *,
    layers_bottom_to_top: tuple[AirLayer, ...],
    adjacent_exchanges: tuple[AirLayerExchange, ...],
    local_sources: tuple[AirLayerSource, ...],
    elapsed_seconds: float,
    latent_heat_vaporization_j_kg: float,
) -> StratifiedAirStep:
    """Advance layer-local sources, adjacent exchanges, then local condensation.

    Positive sensible transfer is from the upper layer to the lower layer.
    Positive vapour transfer is likewise upper-to-lower. Both are equal and
    opposite between the two control volumes. Vapour transfer is driven by
    specific humidity (vapour mass / dry-air mass), not vapour mass density.

    Explicit monotonicity limits are enforced: each layer's sum of thermal
    conductance times dt / areal heat capacity must not exceed one, and each
    layer's sum of vapour conductance times dt / dry-air mass must not exceed
    one. These are conservative sufficient limits for this nearest-neighbour
    exchange operator, not a substitute for convergence studies.
    """
    if not layers_bottom_to_top or not isfinite(elapsed_seconds) or elapsed_seconds <= 0:
        raise ValueError("at least one layer and a finite positive timestep are required")
    if not isfinite(latent_heat_vaporization_j_kg) or latent_heat_vaporization_j_kg <= 0:
        raise ValueError("latent heat must be finite and positive")
    ids = [layer.layer_id for layer in layers_bottom_to_top]
    if len(set(ids)) != len(ids):
        raise ValueError("air-layer IDs must be unique")
    for lower, upper in zip(layers_bottom_to_top, layers_bottom_to_top[1:]):
        if abs(lower.top_height_m - upper.bottom_height_m) > 1e-9:
            raise ValueError("air layers must be contiguous and ordered bottom-to-top")
    by_id = {layer.layer_id: layer for layer in layers_bottom_to_top}
    if len({(x.lower_layer_id, x.upper_layer_id) for x in adjacent_exchanges}) != len(adjacent_exchanges):
        raise ValueError("duplicate adjacent-layer exchange")
    expected_pairs = {(a.layer_id, b.layer_id) for a, b in zip(
        layers_bottom_to_top, layers_bottom_to_top[1:]
    )}
    actual_pairs = {(x.lower_layer_id, x.upper_layer_id) for x in adjacent_exchanges}
    if actual_pairs != expected_pairs:
        raise ValueError("exactly one exchange definition is required for each adjacent layer pair")
    if len({x.layer_id for x in local_sources}) != len(local_sources):
        raise ValueError("at most one local source may be supplied per layer")
    if not {x.layer_id for x in local_sources}.issubset(set(ids)):
        raise ValueError("local source references an unknown layer")

    source_by_id = {x.layer_id: x for x in local_sources}
    heat_budget = {key: 0.0 for key in ids}
    vapour_budget = {key: 0.0 for key in ids}
    heat_stability = {key: 0.0 for key in ids}
    vapour_stability = {key: 0.0 for key in ids}
    for exchange in adjacent_exchanges:
        lower = by_id[exchange.lower_layer_id]
        upper = by_id[exchange.upper_layer_id]
        heat_stability[lower.layer_id] += (
            exchange.sensible_conductance_w_m2_k
            * elapsed_seconds / lower.properties.areal_heat_capacity_j_m2_k
        )
        heat_stability[upper.layer_id] += (
            exchange.sensible_conductance_w_m2_k
            * elapsed_seconds / upper.properties.areal_heat_capacity_j_m2_k
        )
        vapour_stability[lower.layer_id] += (
            exchange.vapour_conductance_kg_dry_air_m2_s
            * elapsed_seconds / lower.properties.dry_air_mass_kg_m2
        )
        vapour_stability[upper.layer_id] += (
            exchange.vapour_conductance_kg_dry_air_m2_s
            * elapsed_seconds / upper.properties.dry_air_mass_kg_m2
        )
        heat_flux = exchange.sensible_conductance_w_m2_k * (
            upper.state.temperature_k - lower.state.temperature_k
        )
        lower_q = lower.state.water_vapour_kg_m2 / lower.properties.dry_air_mass_kg_m2
        upper_q = upper.state.water_vapour_kg_m2 / upper.properties.dry_air_mass_kg_m2
        vapour_flux = exchange.vapour_conductance_kg_dry_air_m2_s * (upper_q - lower_q)
        heat_energy = heat_flux * elapsed_seconds
        vapour_mass = vapour_flux * elapsed_seconds
        heat_budget[lower.layer_id] += heat_energy
        heat_budget[upper.layer_id] -= heat_energy
        vapour_budget[lower.layer_id] += vapour_mass
        vapour_budget[upper.layer_id] -= vapour_mass

    if any(v > 1.0 + 1e-12 for v in heat_stability.values()):
        raise ValueError("thermal exchange timestep exceeds explicit stability limit")
    if any(v > 1.0 + 1e-12 for v in vapour_stability.values()):
        raise ValueError("vapour exchange timestep exceeds explicit positivity limit")

    results = []
    layers_after = []
    total_source_heat = total_condensation_heat = 0.0
    total_source_vapour_latent = 0.0
    initial_vapour_latent = sum(
        x.state.water_vapour_kg_m2 * latent_heat_vaporization_j_kg
        for x in layers_bottom_to_top
    )
    initial_water = sum(x.state.water_vapour_kg_m2 + x.state.liquid_condensate_kg_m2
                        for x in layers_bottom_to_top)
    for layer in layers_bottom_to_top:
        source = source_by_id.get(layer.layer_id, AirLayerSource(layer.layer_id, 0.0, 0.0))
        sensible_source = source.sensible_energy_j_m2
        vapour_after = (layer.state.water_vapour_kg_m2 + source.vapour_mass_kg_m2
                        + vapour_budget[layer.layer_id])
        if vapour_after < -1e-12:
            raise ValueError("interlayer transfer would make layer vapour mass negative")
        vapour_after = max(0.0, vapour_after)
        sensible_energy = sensible_source + heat_budget[layer.layer_id]
        temperature = layer.state.temperature_k + (
            sensible_energy / layer.properties.areal_heat_capacity_j_m2_k
        )
        if not isfinite(temperature) or not 273.15 <= temperature <= 323.15:
            raise ValueError("air-layer temperature left the liquid-water model range")
        exchanged = AirMoistureState(
            temperature, vapour_after, layer.state.liquid_condensate_kg_m2
        )
        condensation = equilibrate_condensation(
            exchanged, layer.properties,
            latent_heat_vaporization_j_kg=latent_heat_vaporization_j_kg,
        )
        after = condensation.state_after
        updated_layer = AirLayer(
            layer.layer_id, layer.bottom_height_m, layer.top_height_m,
            layer.properties, after,
        )
        layers_after.append(updated_layer)
        source_vapour_latent = source.vapour_mass_kg_m2 * latent_heat_vaporization_j_kg
        interlayer_vapour_latent = vapour_budget[layer.layer_id] * latent_heat_vaporization_j_kg
        vapour_latent_before = layer.state.water_vapour_kg_m2 * latent_heat_vaporization_j_kg
        vapour_latent_after = after.water_vapour_kg_m2 * latent_heat_vaporization_j_kg
        sensible_storage_change = layer.properties.areal_heat_capacity_j_m2_k * (after.temperature_k - layer.state.temperature_k)
        layer_energy_residual = sensible_storage_change + vapour_latent_after - vapour_latent_before - sensible_source - heat_budget[layer.layer_id] - source_vapour_latent - interlayer_vapour_latent
        results.append(AirLayerStep(layer.layer_id, layer.state, exchanged, after, sensible_source, heat_budget[layer.layer_id], vapour_budget[layer.layer_id], source_vapour_latent, interlayer_vapour_latent, vapour_latent_before, vapour_latent_after, sensible_storage_change, layer_energy_residual, condensation))
        total_source_heat += sensible_source
        total_source_vapour_latent += source_vapour_latent
        total_condensation_heat += condensation.latent_heat_released_j_m2

    heat_exchange_residual = sum(heat_budget.values())
    vapour_exchange_residual = sum(vapour_budget.values())
    final_water = sum(x.state.water_vapour_kg_m2 + x.state.liquid_condensate_kg_m2
                      for x in layers_after)
    source_water = sum(x.vapour_mass_kg_m2 for x in local_sources)
    water_residual = initial_water + source_water - final_water
    sensible_change = sum(
        layer.properties.areal_heat_capacity_j_m2_k
        * (after.state.temperature_k - before.state.temperature_k)
        for before, after in zip(layers_bottom_to_top, layers_after)
    )
    energy_residual = sensible_change - total_source_heat - total_condensation_heat
    final_vapour_latent = sum(x.state.water_vapour_kg_m2 * latent_heat_vaporization_j_kg for x in layers_after)
    moist_energy_residual = sensible_change + final_vapour_latent - initial_vapour_latent - total_source_heat - total_source_vapour_latent
    return StratifiedAirStep(tuple(layers_after), tuple(results), heat_exchange_residual, vapour_exchange_residual, water_residual, energy_residual, initial_vapour_latent, final_vapour_latent, total_source_vapour_latent, moist_energy_residual)
