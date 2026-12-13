import pytest

from nca.layered_soil import (
    SoilLayerProperties, SoilLayerState, advance_layered_soil,
)


def layer(thickness=0.2, theta=0.35, k=1e-6, thermal=1.0):
    return SoilLayerProperties(
        thickness_m=thickness,
        porosity=0.45,
        residual_water_content=0.05,
        van_genuchten_alpha_per_m=2.0,
        van_genuchten_n=1.6,
        saturated_hydraulic_conductivity_m_s=k,
        thermal_conductivity_w_m_k=thermal,
        dry_volumetric_heat_capacity_j_m3_k=1.2e6,
    )


def test_downward_water_transfer_conserves_mass_between_layers():
    props = (layer(), layer())
    states = (
        SoilLayerState(60.0, 290.0),
        SoilLayerState(30.0, 290.0),
    )
    result = advance_layered_soil(
        properties=props, states=states, elapsed_seconds=600.0
    )
    moved = result.interface_water_exchanges[0].net_downward_kg_m2
    assert moved > 0
    assert result.states_after[0].water_storage_kg_m2 < states[0].water_storage_kg_m2
    assert result.states_after[1].water_storage_kg_m2 > states[1].water_storage_kg_m2
    assert abs(result.total_water_residual_kg_m2) < 1e-9
    assert max(abs(v) for v in result.layer_water_residuals_kg_m2) < 1e-9


def test_water_potential_gradient_can_drive_upward_transfer():
    props = (layer(), layer())
    states = (
        SoilLayerState(30.0, 290.0),
        SoilLayerState(65.0, 290.0),
    )
    result = advance_layered_soil(
        properties=props, states=states, elapsed_seconds=600.0
    )
    assert result.interface_water_exchanges[0].net_downward_kg_m2 < 0


def test_top_boundary_and_bottom_drainage_are_explicit_and_conservative():
    props = (layer(), layer())
    states = (SoilLayerState(40.0, 290.0), SoilLayerState(50.0, 290.0))
    result = advance_layered_soil(
        properties=props, states=states, elapsed_seconds=300.0,
        top_infiltration_kg_m2=5.0, top_evaporation_kg_m2=2.0,
    )
    assert result.top_infiltration_kg_m2 == 5.0
    assert result.top_evaporation_kg_m2 == 2.0
    assert result.bottom_drainage_kg_m2 >= 0
    assert abs(result.total_water_residual_kg_m2) < 1e-9


def test_heat_moves_down_gradient_and_energy_closes():
    props = (layer(thermal=0.8), layer(thermal=1.6))
    states = (SoilLayerState(40.0, 300.0), SoilLayerState(40.0, 280.0))
    result = advance_layered_soil(
        properties=props, states=states, elapsed_seconds=60.0
    )
    heat = result.interface_heat_exchanges[0].downward_energy_j_m2
    assert heat > 0
    assert result.states_after[0].temperature_k < states[0].temperature_k
    assert result.states_after[1].temperature_k > states[1].temperature_k
    assert abs(result.total_energy_residual_j_m2) < 1e-9
    assert sum(result.layer_energy_changes_j_m2) == pytest.approx(heat)


def test_boundary_heat_fluxes_close_energy_accounting():
    props = (layer(), layer())
    states = (SoilLayerState(40.0, 290.0), SoilLayerState(40.0, 290.0))
    result = advance_layered_soil(
        properties=props, states=states, elapsed_seconds=10.0,
        top_heat_flux_w_m2=100.0, bottom_heat_flux_w_m2=20.0,
    )
    assert sum(result.layer_energy_changes_j_m2) == pytest.approx(800.0)
    assert abs(result.total_energy_residual_j_m2) < 1e-9


def test_invalid_layer_configuration_is_rejected():
    with pytest.raises(ValueError):
        layer(theta=0.5)
    with pytest.raises(ValueError):
        SoilLayerState(-1.0, 290.0)
