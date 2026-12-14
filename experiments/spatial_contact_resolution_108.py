"""Audit where continuous contact geometry is lost in the current touch path."""
import math

from nca.active_exploration import MotorCommand
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject
from nca.receptor_adaptation import AdaptationMode
from nca.sensory_signal_bridge import touch_signals


def run(angles, *, sectors=8):
    objects = tuple(
        PhysicalObject(
            f"private-{index}",
            (0.6 * math.cos(math.radians(angle)),
             0.6 * math.sin(math.radians(angle))),
            0.2, 1.0, 0.5,
        )
        for index, angle in enumerate(angles)
    )
    world = EmbodiedWorld(objects, vision_range=3.0)
    step = world.execute(
        Body(radius=0.5), MotorCommand("spatial-probe", (0.0, 0.0), 0.8)
    )
    frame = AdaptiveCellularTouchSensor(sectors=sectors).read(step.perceptions)
    signals = touch_signals(frame, sectors=sectors)
    active = [
        (item.location, round(item.activation, 4))
        for item in signals
        if item.channel == AdaptationMode.CHANGE_SENSITIVE.value
        and item.activation > 0.0
    ]
    return {
        "angles_degrees": angles,
        "continuous_contact_locations": [
            tuple(round(value, 5) for value in item.body_surface_location)
            for item in step.perceptions
        ],
        "active_sector_indices": [
            index for index, value in enumerate(frame.sector_strains) if value > 0
        ],
        "exported_active_locations": active,
    }


def main():
    print("Prototype 108: continuous contact geometry vs sectorized touch output")
    for angles in ((5.0,), (5.0, 15.0), (5.0, 80.0), (44.0,), (46.0,)):
        print(run(angles))
    print(
        "Interpretation: source geometry is continuous, but the current receptor "
        "sheet merges contacts per sector by maximum and the bridge exports "
        "sector midpoints. This is a model-resolution artifact, not measured "
        "human spatial acuity."
    )


if __name__ == "__main__":
    main()
