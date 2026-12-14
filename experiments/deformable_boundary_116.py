"""Run independent-versus-coupled static boundary contact comparisons."""
from nca.deformable_boundary import solve_radial_boundary_contact


def main():
    for count in (16, 32, 64, 128):
        for coupling in (0.0, 0.15):
            result = solve_radial_boundary_contact(
                sample_count=count,
                body_radius=1.0,
                obstacle_center=(1.3, 0.0),
                obstacle_radius=0.5,
                radial_stiffness=1.0,
                neighbor_stiffness=coupling,
                tolerance=1e-9,
            )
            print({
                "samples": count,
                "neighbor_stiffness": coupling,
                "status": result.status,
                "iterations": result.iterations,
                "energy": round(result.energy, 10),
                "max_inward_displacement": round(-min(result.displacements), 10),
                "contact_samples": sum(value > 1e-8 for value in result.contact_multipliers),
                "kkt_residual": round(result.kkt_residual, 12),
                "minimum_segment_clearance": (
                    None if result.minimum_segment_clearance is None
                    else round(result.minimum_segment_clearance, 12)
                ),
            })


if __name__ == "__main__":
    main()
