"""Run paired independent/coupled state trajectories under identical inputs."""
from nca.spatial_coupling_comparison import SpatialCouplingComparison

def main():
    models = {
        "independent": SpatialCouplingComparison(sample_count=32, response_rate=0.25, diffusion_rate=0.0),
        "coupled": SpatialCouplingComparison(sample_count=32, response_rate=0.25, diffusion_rate=0.2),
    }
    scenarios = (("single_site_pulse", ((0, 1.0),)), ("no_new_input_1", ()),
                 ("no_new_input_2", ()), ("distant_site_pulse", ((16, 0.7),)), ("no_new_input_3", ()))
    for label, inputs in scenarios:
        for name, model in models.items():
            f = model.update(inputs)
            print({"case": label, "model": name, "tick": f.tick,
                   "active_cells": sum(v > 0 for v in (f.local_states if name == "independent" else f.coupled_states)),
                   "peak": round(max(f.local_states if name == "independent" else f.coupled_states), 6),
                   "total": round(sum(f.local_states if name == "independent" else f.coupled_states), 6)})

if __name__ == "__main__": main()