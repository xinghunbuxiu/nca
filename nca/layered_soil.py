"""Layered one-dimensional soil water and heat transport.

Water flow uses an explicit van Genuchten--Mualem retention/conductivity
parameterization and Darcy fluxes between layer centres. Heat uses Fourier
conduction with harmonic interface conductivity. This is an explicit,
finite-volume approximation, not a full Richards-equation solver.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt

WATER_DENSITY_KG_M3 = 1000.0
WATER_HEAT_CAPACITY_J_KG_K = 4186.0


@dataclass(frozen=True)
class SoilLayerProperties:
    thickness_m: float
    porosity: float
    residual_water_content: float
    van_genuchten_alpha_per_m: float
    van_genuchten_n: float
    saturated_hydraulic_conductivity_m_s: float
    thermal_conductivity_w_m_k: float
    dry_volumetric_heat_capacity_j_m3_k: float

    def __post_init__(self) -> None:
        values = (
            self.thickness_m, self.porosity, self.residual_water_content,
            self.van_genuchten_alpha_per_m, self.van_genuchten_n,
            self.saturated_hydraulic_conductivity_m_s,
            self.thermal_conductivity_w_m_k,
            self.dry_volumetric_heat_capacity_j_m3_k,
        )
        if not all(isfinite(v) for v in values):
            raise ValueError("soil layer properties must be finite")
        if self.thickness_m <= 0 or not 0 < self.porosity <= 1:
            raise ValueError("layer thickness and porosity must be positive")
        if not 0 <= self.residual_water_content < self.porosity:
            raise ValueError("residual water content must be below porosity")
        if self.van_genuchten_alpha_per_m <= 0 or self.van_genuchten_n <= 1:
            raise ValueError("van Genuchten alpha must be positive and n > 1")
        if min(self.saturated_hydraulic_conductivity_m_s,
               self.thermal_conductivity_w_m_k,
               self.dry_volumetric_heat_capacity_j_m3_k) <= 0:
            raise ValueError("conductivity and dry heat capacity must be positive")

    @property
    def water_capacity_kg_m2(self) -> float:
        return self.porosity * self.thickness_m * WATER_DENSITY_KG_M3


@dataclass(frozen=True)
class SoilLayerState:
    water_storage_kg_m2: float
    temperature_k: float

    def __post_init__(self) -> None:
        if not isfinite(self.water_storage_kg_m2) or self.water_storage_kg_m2 < 0:
            raise ValueError("layer water storage must be finite and non-negative")
        if not isfinite(self.temperature_k) or self.temperature_k <= 0:
            raise ValueError("layer temperature must be finite and positive")


@dataclass(frozen=True)
class LayerWaterExchange:
    upper_to_lower_kg_m2: float
    lower_to_upper_kg_m2: float
    net_downward_kg_m2: float


@dataclass(frozen=True)
class LayerHeatExchange:
    downward_energy_j_m2: float


@dataclass(frozen=True)
class LayeredSoilStep:
    states_after: tuple[SoilLayerState, ...]
    interface_water_exchanges: tuple[LayerWaterExchange, ...]
    interface_heat_exchanges: tuple[LayerHeatExchange, ...]
    top_infiltration_kg_m2: float
    top_evaporation_kg_m2: float
    bottom_drainage_kg_m2: float
    top_heat_energy_j_m2: float
    bottom_heat_energy_j_m2: float
    layer_water_residuals_kg_m2: tuple[float, ...]
    total_water_residual_kg_m2: float
    layer_energy_changes_j_m2: tuple[float, ...]
    total_energy_residual_j_m2: float


def _retention_and_conductivity(
    storage_kg_m2: float, p: SoilLayerProperties
) -> tuple[float, float]:
    theta = storage_kg_m2 / (WATER_DENSITY_KG_M3 * p.thickness_m)
    se = min(1.0, max(1e-9, (theta - p.residual_water_content) /
                      (p.porosity - p.residual_water_content)))
    m = 1.0 - 1.0 / p.van_genuchten_n
    pressure_head = -((se ** (-1.0 / m) - 1.0) ** (1.0 / p.van_genuchten_n)) / p.van_genuchten_alpha_per_m
    inner = 1.0 - (1.0 - se ** (1.0 / m)) ** m
    conductivity = p.saturated_hydraulic_conductivity_m_s * sqrt(se) * inner * inner
    return pressure_head, conductivity


def _harmonic(a: float, b: float) -> float:
    return 0.0 if a + b == 0 else 2.0 * a * b / (a + b)


def advance_layered_soil(
    *,
    properties: tuple[SoilLayerProperties, ...],
    states: tuple[SoilLayerState, ...],
    elapsed_seconds: float,
    top_infiltration_kg_m2: float = 0.0,
    top_evaporation_kg_m2: float = 0.0,
    top_heat_flux_w_m2: float = 0.0,
    bottom_heat_flux_w_m2: float = 0.0,
) -> LayeredSoilStep:
    """Advance one explicit finite-volume step.

    Positive top heat flux enters the soil; positive bottom heat flux leaves it.
    Positive interface water/heat flux is downward. The lower boundary uses
    free drainage (unit hydraulic gradient), while the upper boundary receives
    prescribed infiltration and evaporation masses.
    """
    n = len(properties)
    if n < 2 or len(states) != n:
        raise ValueError("at least two layers and one state per layer are required")
    scalars = (elapsed_seconds, top_infiltration_kg_m2,
               top_evaporation_kg_m2, top_heat_flux_w_m2, bottom_heat_flux_w_m2)
    if not all(isfinite(v) for v in scalars) or elapsed_seconds <= 0:
        raise ValueError("step and boundary fluxes must be finite; step must be positive")
    if min(top_infiltration_kg_m2, top_evaporation_kg_m2) < 0:
        raise ValueError("water boundary masses cannot be negative")
    for p, s in zip(properties, states):
        if s.water_storage_kg_m2 > p.water_capacity_kg_m2:
            raise ValueError("initial layer water exceeds pore capacity")

    # Interface Darcy fluxes, positive downward. Total head is pressure head
    # minus depth because elevation is negative below the soil surface.
    centres = []
    depth = 0.0
    for p in properties:
        centres.append(depth + 0.5 * p.thickness_m)
        depth += p.thickness_m
    water_fluxes = []
    for i in range(n - 1):
        hu, ku = _retention_and_conductivity(states[i].water_storage_kg_m2, properties[i])
        hl, kl = _retention_and_conductivity(states[i + 1].water_storage_kg_m2, properties[i + 1])
        total_u, total_l = hu - centres[i], hl - centres[i + 1]
        distance = centres[i + 1] - centres[i]
        flux = -_harmonic(ku, kl) * (total_l - total_u) / distance
        mass = flux * WATER_DENSITY_KG_M3 * elapsed_seconds
        if mass >= 0:
            mass = min(mass, states[i].water_storage_kg_m2,
                       properties[i + 1].water_capacity_kg_m2 - states[i + 1].water_storage_kg_m2)
        else:
            mass = -min(-mass, states[i + 1].water_storage_kg_m2,
                        properties[i].water_capacity_kg_m2 - states[i].water_storage_kg_m2)
        water_fluxes.append(mass)

    # Bottom free drainage is K(theta) with unit downward hydraulic gradient.
    _, bottom_k = _retention_and_conductivity(states[-1].water_storage_kg_m2, properties[-1])
    bottom_drainage = min(bottom_k * WATER_DENSITY_KG_M3 * elapsed_seconds,
                          states[-1].water_storage_kg_m2)

    # Explicit top boundary: evaporation is limited by top-layer water after
    # infiltration. Top infiltration is limited by remaining pore space.
    top_infiltration = min(top_infiltration_kg_m2,
                           properties[0].water_capacity_kg_m2 - states[0].water_storage_kg_m2)
    top_evaporation = min(top_evaporation_kg_m2,
                          states[0].water_storage_kg_m2 + top_infiltration)

    water_after = []
    water_residuals = []
    for i, (p, s) in enumerate(zip(properties, states)):
        incoming = top_infiltration if i == 0 else max(0.0, water_fluxes[i - 1])
        outgoing = top_evaporation if i == 0 else 0.0
        if i > 0:
            outgoing += max(0.0, -water_fluxes[i - 1])
        if i < n - 1:
            outgoing += max(0.0, water_fluxes[i])
        else:
            outgoing += bottom_drainage
        if i < n - 1:
            incoming += max(0.0, -water_fluxes[i])
        storage = s.water_storage_kg_m2 + incoming - outgoing
        if storage < -1e-8 or storage > p.water_capacity_kg_m2 + 1e-8:
            raise ArithmeticError("explicit water step exceeded a layer storage bound")
        storage = min(p.water_capacity_kg_m2, max(0.0, storage))
        water_after.append(storage)
        water_residuals.append(s.water_storage_kg_m2 + (top_infiltration if i == 0 else 0.0)
                               - (top_evaporation if i == 0 else 0.0)
                               - (bottom_drainage if i == n - 1 else 0.0)
                               + (max(0.0, -water_fluxes[i - 1]) if i > 0 else 0.0)
                               - (max(0.0, water_fluxes[i - 1]) if i > 0 else 0.0)
                               + (max(0.0, -water_fluxes[i]) if i < n - 1 else 0.0)
                               - (max(0.0, water_fluxes[i]) if i < n - 1 else 0.0)
                               - storage)

    # Fourier heat fluxes; interface conductivity is the harmonic mean.
    heat_fluxes = []
    for i in range(n - 1):
        k = _harmonic(properties[i].thermal_conductivity_w_m_k,
                      properties[i + 1].thermal_conductivity_w_m_k)
        distance = centres[i + 1] - centres[i]
        heat_fluxes.append(-k * (states[i + 1].temperature_k - states[i].temperature_k)
                           / distance * elapsed_seconds)
    energy_changes = []
    states_after = []
    for i, (p, s) in enumerate(zip(properties, states)):
        incoming = top_heat_flux_w_m2 * elapsed_seconds if i == 0 else heat_fluxes[i - 1]
        outgoing = bottom_heat_flux_w_m2 * elapsed_seconds if i == n - 1 else (
            heat_fluxes[i] if i < n - 1 else 0.0)
        delta = incoming - outgoing
        theta_after = water_after[i] / (WATER_DENSITY_KG_M3 * p.thickness_m)
        capacity = (p.dry_volumetric_heat_capacity_j_m3_k
                    + theta_after * WATER_DENSITY_KG_M3 * WATER_HEAT_CAPACITY_J_KG_K) * p.thickness_m
        temp_after = s.temperature_k + delta / capacity
        if not isfinite(temp_after) or temp_after <= 0:
            raise ValueError("heat step produced a non-physical layer temperature")
        states_after.append(SoilLayerState(water_after[i], temp_after))
        energy_changes.append(delta)
    total_water_before = sum(s.water_storage_kg_m2 for s in states)
    total_water_after = sum(s.water_storage_kg_m2 for s in states_after)
    water_residual = (total_water_before + top_infiltration - top_evaporation
                      - bottom_drainage - total_water_after)
    total_energy_residual = (sum(energy_changes) -
                             (top_heat_flux_w_m2 - bottom_heat_flux_w_m2) * elapsed_seconds)
    return LayeredSoilStep(
        states_after=tuple(states_after),
        interface_water_exchanges=tuple(LayerWaterExchange(
            max(0.0, q), max(0.0, -q), q) for q in water_fluxes),
        interface_heat_exchanges=tuple(LayerHeatExchange(q) for q in heat_fluxes),
        top_infiltration_kg_m2=top_infiltration,
        top_evaporation_kg_m2=top_evaporation,
        bottom_drainage_kg_m2=bottom_drainage,
        top_heat_energy_j_m2=top_heat_flux_w_m2 * elapsed_seconds,
        bottom_heat_energy_j_m2=bottom_heat_flux_w_m2 * elapsed_seconds,
        layer_water_residuals_kg_m2=tuple(water_residuals),
        total_water_residual_kg_m2=water_residual,
        layer_energy_changes_j_m2=tuple(energy_changes),
        total_energy_residual_j_m2=total_energy_residual,
    )
