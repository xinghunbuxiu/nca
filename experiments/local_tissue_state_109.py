"""Probe locality and identity loss in the existing sector tissue model."""
import math

from nca.embodied_world import PerceivedObject
from nca.tissue_mechanics import SurfaceTissueMechanics, TissueMechanicalParameters


def contact(name, angle_degrees, strain):
    angle = math.radians(angle_degrees)
    return PerceivedObject(
        observation_id=name,
        sequence=1,
        features=(),
        position=(0.0, 0.0),
        contact=True,
        mechanical_strain=strain,
        body_surface_location=(math.cos(angle), math.sin(angle)),
    )


def make_tissue():
    return SurfaceTissueMechanics(
        TissueMechanicalParameters(sectors=8, response_rate=0.5)
    )


def main():
    print("same-sector contacts: independent sources vs shared state")
    tissue = make_tissue()
    filtered, frame = tissue.filter_perceptions((
        contact("contact-a", 2.0, 0.3),
        contact("contact-b", 12.0, 0.9),
    ))
    print({
        "contact_count": len(filtered),
        "merged_sector_input": frame.external_sector_strains[0],
        "single_sector_internal_state": frame.internal_sector_strains[0],
        "per_contact_filtered_outputs": [item.mechanical_strain for item in filtered],
    })

    print("moving contact: state remains attached to sector bins")
    tissue = make_tissue()
    for _ in range(4):
        tissue.filter_perceptions((contact("moving", 2.0, 0.8),))
    filtered, frame = tissue.filter_perceptions((contact("moving", 50.0, 0.6),))
    print({
        "old_sector_residual": round(frame.internal_sector_strains[0], 6),
        "new_sector_state": round(frame.internal_sector_strains[1], 6),
        "moving_contact_output": round(filtered[0].mechanical_strain, 6),
    })

    print("same max input: one contact vs two contacts")
    one = make_tissue()
    two = make_tissue()
    _, one_frame = one.filter_perceptions((contact("single", 5.0, 0.8),))
    _, two_frame = two.filter_perceptions((
        contact("first", 2.0, 0.4),
        contact("second", 12.0, 0.8),
    ))
    print({
        "one_contact_state": one_frame.internal_sector_strains[0],
        "two_contact_state": two_frame.internal_sector_strains[0],
        "states_identical": one_frame.internal_sector_strains == two_frame.internal_sector_strains,
    })


if __name__ == "__main__":
    main()
