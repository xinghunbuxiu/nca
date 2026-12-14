"""Audit what the current embodied contact proxy does and does not represent."""
from nca.active_exploration import MotorCommand
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


def observe(*, contact_force: float, resistance: float):
    world = EmbodiedWorld([
        PhysicalObject(
            object_id="private-world-object",
            position=(0.4, 0.0),
            radius=0.25,
            resistance=resistance,
            surface_response=0.5,
        )
    ])
    body = Body(position=(0.0, 0.0), radius=0.25)
    first = world.execute(
        body,
        MotorCommand("initial", (0.0, 0.0), contact=contact_force),
    ).perceptions[0]
    second = world.execute(
        body,
        MotorCommand("hold", (0.0, 0.0), contact=0.0),
    ).perceptions[0]
    return first, second


def main():
    for force in (0.0, 0.2, 1.0):
        first, second = observe(contact_force=force, resistance=0.1)
        print({
            "contact_force_command": force,
            "initial_geometry_proxy": round(first.mechanical_strain, 6),
            "initial_contact_response_feature": tuple(
                feature for feature in first.features
                if feature.startswith("contact-response:")
            ),
            "next_frame_geometry_proxy": round(second.mechanical_strain, 6),
        })

    print("resistance comparison")
    for resistance in (0.1, 0.5, 0.9):
        first, second = observe(contact_force=1.0, resistance=resistance)
        print({
            "object_resistance_parameter": resistance,
            "initial_geometry_proxy": round(first.mechanical_strain, 6),
            "next_frame_geometry_proxy": round(second.mechanical_strain, 6),
        })


if __name__ == "__main__":
    main()
